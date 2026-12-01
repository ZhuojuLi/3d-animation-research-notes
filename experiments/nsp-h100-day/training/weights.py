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
ARM_CORPUS = {
    "weighted_nsp_edits": "nsp",
    "short_edits": "short",
    "raw_edits": "raw",
    "nsp_mixedaug_edits": "nsp",
    "raw_mixedaug_edits": "raw",
}
SEEDS = DESIGN["paired_training_seeds"]
MIXED = DESIGN["mixed_history_control"]["arm_ids"]
CHECKPOINT_FILES = ("adapter/adapter_model.safetensors", "adapter/adapter_config.json", "train_diagnostics.json")
COMMON = {
    "loss_mode": "standard", "loss_norm": "slot_matched", "template_family": "qwen38",
    "think_weight": 0.5, "content_weight": 1.0, "tool_weight": 1.0, "end_token_weight": 1.0,
    "epochs": 2, "grad_accum": 4, "lr": 0.00015, "lora_r": 16, "lora_alpha": 32,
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


def params(arm, seed):
    mixed = arm in MIXED
    return dict(COMMON, seed=seed, history_strip_prob=0.5 if mixed else 0.0,
                history_aug_mode="mixed" if mixed else "strip", supervise_end_tokens=True)


def check_inputs(bundle):
    for file, digest in ASSETS["base_sha256"].items():
        checked(bundle / "base" / file, digest)
    for name, desc in ASSETS["corpora"].items():
        checked(bundle / "corpora" / f"{name}.jsonl", desc["sha256"])


def check_recipe(dest, arm, seed):
    diag = json.loads((dest / "train_diagnostics.json").read_text())
    cfg = json.loads((dest / "adapter/adapter_config.json").read_text())
    args = diag["args"]
    expected = params(arm, seed)
    for key, value in expected.items():
        if args.get(key) != value:
            raise ValueError(f"{dest}: training argument {key} differs from {value}")
    if (diag["num_train_samples"], diag["total_opt_steps"], cfg["r"], cfg["lora_alpha"]) != (68, 34, 16, 32):
        raise ValueError(f"{dest}: invalid fit dimensions")
    if cfg["peft_type"] != "LORA" or cfg["task_type"] != "CAUSAL_LM":
        raise ValueError(f"{dest}: invalid adapter type")


def make_receipt(dest, arm, seed, source):
    check_recipe(dest, arm, seed)
    receipt = {
        "arm": arm, "seed": seed, "source": source, "base": ASSETS["base_id"],
        "corpus_sha256": ASSETS["corpora"][ARM_CORPUS[arm]]["sha256"],
        "ref_sha256": ASSETS["corpora"]["raw"]["sha256"],
        "sha256": {f: sha(dest / f) for f in CHECKPOINT_FILES},
    }
    write_json(dest / "receipt.json", receipt)


def check_one(dest, arm, seed):
    if not (dest / "receipt.json").exists():
        archived = ASSETS["reusable"].get(f"{arm}_s{seed}")
        if archived is None:
            raise ValueError(f"{dest}: a new fit requires its training receipt")
        # Public weights-only snapshots carry a portable PEFT config. Pin all config fields
        # as well as the LoRA bytes; the order of the target module names has no meaning.
        checked(dest / "adapter/adapter_model.safetensors", archived["sha256"]["adapter/adapter_model.safetensors"])
        config = json.loads((dest / "adapter/adapter_config.json").read_text())
        config["target_modules"] = sorted(config["target_modules"])
        canonical = json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(canonical).hexdigest() != ASSETS["portable_adapter_config_sha256"]:
            raise ValueError(f"{dest}: portable adapter config differs from the frozen recipe")
        return
    r = json.loads((dest / "receipt.json").read_text())
    if (r["arm"], r["seed"], r["base"], r["corpus_sha256"], r["ref_sha256"]) != (
        arm, seed, ASSETS["base_id"], ASSETS["corpora"][ARM_CORPUS[arm]]["sha256"], ASSETS["corpora"]["raw"]["sha256"],
    ):
        raise ValueError(f"{dest}: invalid model receipt")
    for key in CHECKPOINT_FILES:
        checked(dest / key, r["sha256"][key])
    if r["source"] == "archived":
        pinned = ASSETS["reusable"][f"{arm}_s{seed}"]["sha256"]
        if r["sha256"] != pinned:
            raise ValueError(f"{dest}: archived weight disagrees with the pinned fit")
    check_recipe(dest, arm, seed)


def missing(bundle):
    todo = []
    for arm in ARM_CORPUS:
        for seed in SEEDS:
            dest = model_dir(bundle, arm, seed)
            if dest.exists():
                check_one(dest, arm, seed)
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
        for name in [*ASSETS["base_sha256"], "LICENSE"]:
            transfer(workspace / "models/Qwen3-8B" / name, staged / "base" / name, args.hardlink)
        for name, d in ASSETS["corpora"].items():
            transfer(proj / d["source"], staged / "corpora" / f"{name}.jsonl", args.hardlink)
        check_inputs(staged)
        if not args.skip_adapters:
            for arm in ARM_CORPUS:
                for seed in SEEDS:
                    ref = ASSETS["reusable"].get(f"{arm}_s{seed}")
                    if ref is None:
                        continue
                    dest = model_dir(staged, arm, seed)
                    for f, digest in ref["sha256"].items():
                        transfer(proj / ref["source"] / f, dest / f, args.hardlink)
                        checked(dest / f, digest)
                    make_receipt(dest, arm, seed, "archived")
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
                "--train-jsonl", str(bundle / "corpora" / (ARM_CORPUS[arm] + ".jsonl")),
                "--ref-train-jsonl", str(bundle / "corpora/raw.jsonl"),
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
            make_receipt(stage, arm, seed, "trained")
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
    exp.add_argument("--skip-adapters", action="store_true", help="stage just corpora and base, fit all 30 afresh")
    check = sub.add_parser("check", help="verify the base, frozen corpora, and all present adapters")
    check.add_argument("--complete", action="store_true", help="return nonzero unless all 30 adapters are present")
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
        print(f"Verified input files and {len(SEEDS) * len(ARM_CORPUS) - len(todo)} / 30 adapters")
        for arm, seed in todo:
            print(f"missing {arm}_s{seed}")
        if a.complete and todo:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
