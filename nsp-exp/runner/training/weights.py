#!/usr/bin/env python3
"""Stage immutable Qwen3-8B inputs, verify the experiment grid, and fit missing LoRAs."""

import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE.parent / "design.json").read_text())
ASSETS = json.loads((HERE / "assets.json").read_text())
ARM_CORPUS = DESIGN["primary"]["arm_ids"]
SEEDS = DESIGN["paired_training_seeds"]
CHECKPOINT_FILES = ("adapter/adapter_model.safetensors", "adapter/adapter_config.json", "train_diagnostics.json")
COMMON = {
    "loss_mode": "standard", "loss_norm": "slot_matched", "template_family": "qwen38",
    "think_weight": 0.5, "content_weight": 1.0, "tool_weight": 1.5, "end_token_weight": 1.5,
    "epochs": 3, "grad_accum": 4, "lr": 0.00015, "lora_r": 16, "lora_alpha": 32,
    "max_length": 10240, "max_grad_norm": 1.0, "ce_chunk_size": 256, "reasoning_effort": "medium",
}


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checked(path, expected):
    if sha(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def model_dir(bundle, arm, seed):
    return bundle / "adapters" / f"{arm}_s{seed}"


def corpus_name(arm):
    return "raw_teacher" if arm == "legacy_raw" else arm


def params(arm, seed):
    if arm not in ARM_CORPUS or seed not in SEEDS:
        raise ValueError("Unknown treatment or seed")
    recipe = dict(COMMON, seed=seed, history_strip_prob=0.5, history_aug_mode="mixed",
                  supervise_end_tokens=True)
    if arm == "legacy_raw":
        recipe.update(epochs=2, history_strip_prob=0.0, history_aug_mode="strip",
                      tool_weight=1.0, end_token_weight=1.0)
    return recipe


def check_corpora(bundle):
    rows = {}
    for name, spec in ASSETS["corpora"].items():
        path = bundle / "corpora" / f"{name}.jsonl"
        checked(path, spec["sha256"])
        if name != "validation":
            rows[name] = [json.loads(line) for line in path.read_text().splitlines()]
    gold = rows["raw_teacher"]
    if len(gold) != 68 or len({r["id"] for r in gold}) != 68:
        raise ValueError("Expected 68 distinct reference trajectories")
    def anchors(row):
        messages = [{k: v for k, v in m.items() if k != "reasoning_content" or m["role"] != "assistant"}
                    for m in row["messages"]]
        return row["id"], row["tools"], row["images"], messages
    for arm, group in rows.items():
        if list(map(anchors, group)) != list(map(anchors, gold)):
            raise ValueError(f"{arm}: ordered actions or observations differ from the teacher")
        if [r["messages"] for r in group[40:]] != [r["messages"] for r in gold[40:]]:
            raise ValueError(f"{arm}: the 28 shared late edit demonstrations differ")


def check_inputs(bundle):
    for file, digest in ASSETS["base_sha256"].items():
        checked(bundle / "base" / file, digest)
    check_corpora(bundle)


def check_recipe(dest, arm, seed):
    diag = json.loads((dest / "train_diagnostics.json").read_text())
    cfg = json.loads((dest / "adapter/adapter_config.json").read_text())
    args = diag["args"]
    expected = params(arm, seed)
    for key, value in expected.items():
        if args.get(key) != value:
            raise ValueError(f"{dest}: training argument {key} differs from {value}")
    for key, name in (("train_jsonl", corpus_name(arm)), ("ref_train_jsonl", "raw_teacher"),
                      ("val_jsonl", "validation")):
        if Path(args[key]).name != f"{name}.jsonl":
            raise ValueError(f"{dest}: wrong {key} for {arm}")
    epochs = expected["epochs"]
    if (diag["num_train_samples"], diag["total_opt_steps"], cfg["r"], cfg["lora_alpha"]) != (68, 17 * epochs, 16, 32):
        raise ValueError(f"{dest}: invalid fit dimensions")
    if args.get("apply_adaptive_policy") is not False or diag.get("adaptive_policy") is not None:
        raise ValueError(f"{dest}: this experiment uses a fixed recipe")
    encoding = "whole_trajectories" if arm == "legacy_raw" else "aligned_turn_samples"
    expected_audit = ASSETS["epoch_action_streams"][encoding]
    if diag["epoch_action_audits"] != [dict(expected_audit, epoch=i) for i in range(1, epochs + 1)]:
        raise ValueError(f"{dest}: wrong action-token exposure or ordered token IDs for {encoding}")
    if cfg["peft_type"] != "LORA" or cfg["task_type"] != "CAUSAL_LM":
        raise ValueError(f"{dest}: invalid adapter type")
    logs = diag["logs"]
    if [row["step"] for row in logs] != list(range(1, 17 * epochs + 1)):
        raise ValueError(f"{dest}: incomplete optimizer-step log")
    scales = [row["slot_alphas"] for row in logs]
    if any(set(scale) != {"alpha_think", "alpha_action", "alpha_end"} for scale in scales):
        raise ValueError(f"{dest}: incomplete slot-matched loss weights")
    return scales


def training_identity():
    files = [HERE / "train_lora_sft.py", HERE / "weights.py", HERE / "assets.json", HERE.parent / "design.json"]
    files.extend(sorted((HERE / "thought_proj").glob("*.py")))
    return {str(path.relative_to(HERE.parent)): sha(path) for path in files}


def make_receipt(dest, arm, seed):
    check_recipe(dest, arm, seed)
    write_json(dest / "receipt.json", {
        "experiment": DESIGN["id"], "arm": arm, "seed": seed, "source": "fresh_fit",
        "training_identity": training_identity(), "base": ASSETS["base_id"],
        "corpus_sha256": ASSETS["corpora"][corpus_name(arm)]["sha256"],
        "sha256": {name: sha(dest / name) for name in CHECKPOINT_FILES},
    })


def check_one(dest, arm, seed):
    if not (dest / "receipt.json").is_file():
        raise ValueError(f"{dest}: a new fit requires its training receipt")
    r = json.loads((dest / "receipt.json").read_text())
    if (r["experiment"], r["source"], r["arm"], r["seed"], r["base"], r["corpus_sha256"], r["training_identity"]) != (
        DESIGN["id"], "fresh_fit", arm, seed, ASSETS["base_id"], ASSETS["corpora"][corpus_name(arm)]["sha256"], training_identity()
    ):
        raise ValueError(f"{dest}: invalid fit identity")
    for name in CHECKPOINT_FILES:
        checked(dest / name, r["sha256"][name])
    return check_recipe(dest, arm, seed)


def missing(bundle):
    todo = []
    for seed in SEEDS:
        matched_scales = None
        for arm in ARM_CORPUS:
            dest = model_dir(bundle, arm, seed)
            if dest.exists():
                scales = check_one(dest, arm, seed)
                if arm != "legacy_raw":
                    if matched_scales is not None and matched_scales != scales:
                        raise ValueError(f"{dest}: paired Stage 2 slot weights differ at the same seed")
                    matched_scales = scales
            else:
                todo.append((arm, seed))
    return todo


def transfer(src, dst, hardlink):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if hardlink:
        os.link(src, dst)
    else:
        shutil.copy2(src, dst)


def export(args):
    bundle = args.bundle.resolve()
    workspace = args.workspace.resolve()
    if bundle.exists():
        raise FileExistsError(f"{bundle} exists. Use check to inspect a staged bundle.")
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=bundle.parent) as td:
        staged = Path(td) / "payload"
        proj = workspace / "adaptive-nsp"
        if not args.corpora_only:
            for name in [*ASSETS["base_sha256"], "LICENSE"]:
                transfer(workspace / "models/Qwen3-8B" / name, staged / "base" / name, args.hardlink)
        for name, spec in ASSETS["corpora"].items():
            transfer(proj / spec["source"], staged / "corpora" / f"{name}.jsonl", args.hardlink)
        if args.corpora_only:
            check_corpora(staged)
        else:
            check_inputs(staged)
        staged.rename(bundle)
    print(f"Staged {bundle}")


def fit_one(bundle, arm, seed, env=None):
    """Run one fit on a visible GPU; publish only a completed and verified directory."""
    dest = model_dir(bundle, arm, seed)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with (dest.parent / f".{dest.name}.lock").open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if dest.exists():
            check_one(dest, arm, seed)
            return
        with tempfile.TemporaryDirectory(prefix=f".{dest.name}-", dir=dest.parent) as td:
            stage = Path(td) / "fit"
            cmd = [
                sys.executable, str(HERE / "train_lora_sft.py"), "--model-path", str(bundle / "base"),
                "--train-jsonl", str(bundle / "corpora" / (corpus_name(arm) + ".jsonl")),
                "--ref-train-jsonl", str(bundle / "corpora/raw_teacher.jsonl"),
                "--val-jsonl", str(bundle / "corpora/validation.jsonl"), "--out-dir", str(stage),
            ]
            for key, value in params(arm, seed).items():
                cmd.append("--" + key.replace("_", "-"))
                if value is not True:
                    cmd.append(str(value))
            logs = bundle / "logs"
            logs.mkdir(exist_ok=True)
            with (logs / f"{dest.name}.log").open("a") as log:
                subprocess.run(cmd, check=True, env=env, stdout=log, stderr=subprocess.STDOUT)
            make_receipt(stage, arm, seed)
            stage.rename(dest)
            print(f"Complete: {dest.name}", flush=True)


def fit_all(bundle, device_text):
    from queue import Empty, SimpleQueue
    devices = [d.strip() for d in device_text.split(",")]
    if len(set(devices)) != len(devices) or any(not d for d in devices):
        raise ValueError("CUDA_VISIBLE_DEVICES identifiers must be nonempty and unique")
    work = SimpleQueue()
    for job in missing(bundle):
        work.put(job)

    def worker(device):
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=device)
        while True:
            try:
                arm, seed = work.get_nowait()
            except Empty:
                return
            fit_one(bundle, arm, seed, env)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(devices)) as ex:
        futures = [ex.submit(worker, device) for device in devices]
        for f in concurrent.futures.as_completed(futures):
            f.result()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    exp = sub.add_parser("export", help="stage private inputs from the source machine for transfer")
    exp.add_argument("--workspace", required=True, type=Path, help="parent containing adaptive-nsp and models")
    exp.add_argument("--hardlink", action="store_true", help="same-filesystem staging of read-only sources")
    exp.add_argument("--corpora-only", action="store_true", help="stage the private training and validation JSONLs")
    check = sub.add_parser("check", help="verify the base, frozen corpora, and all present adapters")
    check.add_argument("--complete", action="store_true", help="return nonzero unless all 24 adapters are present")
    fit = sub.add_parser("fit")
    fit.add_argument("--arm", required=True, choices=ARM_CORPUS)
    fit.add_argument("--seed", required=True, type=int, choices=SEEDS)
    many = sub.add_parser("fit-missing")
    many.add_argument("--devices", required=True, help="physical GPU identifiers, comma-separated")
    for command in (exp, check, fit, many):
        command.add_argument("--bundle", required=True, type=Path)
    a = p.parse_args()
    if a.cmd == "export":
        export(a)
        return
    bundle = a.bundle.resolve()
    check_inputs(bundle)
    if a.cmd == "fit":
        fit_one(bundle, a.arm, a.seed)
    elif a.cmd == "fit-missing":
        fit_all(bundle, a.devices)
    else:
        todo = missing(bundle)
        print(f"Verified input files and {len(SEEDS) * len(ARM_CORPUS) - len(todo)} / {len(SEEDS) * len(ARM_CORPUS)} adapters")
        for arm, seed in todo:
            print(f"missing {arm}_s{seed}")
        if a.complete and todo:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
