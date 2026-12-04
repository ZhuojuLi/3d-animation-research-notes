"""Publish and verify weights from the matched experiment by round in the private lzhzju/nsp-exp repository."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

from training import weights

PROJECT_REPO = "lzhzju/nsp-exp"
REFERENCE_ARMS = {
    "v2_projection": ("method_variants/adaptive_nsp_v2/final_3seed", "combo_tw15_etw15_e3"),
    "raw_teacher": ("method_variants/matched_recipe_v2/combo68", "combo_raw_matched"),
    "redist_projection": ("method_variants/matched_recipe_v2/combo68", "combo_redist_matched"),
    "legacy_raw": ("swe_routing_and_edits/late_edit_windows", "late_raw_edit"),
}


def copy_or_link(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source.resolve(), dest)
    except OSError:
        shutil.copyfile(source, dest)


def stage_round3(source, folder):
    result = source / "results/method_variants"
    audit = json.loads((result / "matched_recipe_v2/fresh_cl_4arm_fork/fresh_cl48_interleaved_fork_audit.json").read_text())
    for arm, (suite, original) in REFERENCE_ARMS.items():
        for seed in (42, 123, 777):
            alias = f"{original}_s{seed}"
            src = source / "results" / suite / "sft" / alias / "adapter"
            dst = folder / "adapters" / f"{arm}_s{seed}" / "adapter"
            weights.checked(src / "adapter_model.safetensors", audit["adapter_sha256"][alias])
            copy_or_link(src / "adapter_model.safetensors", dst / "adapter_model.safetensors")
            config = json.loads((src / "adapter_config.json").read_text())
            config["base_model_name_or_path"] = weights.ASSETS["base_id"]
            weights.write_json(dst / "adapter_config.json", config)
    (folder / "README.md").write_text(
        "# Frozen Round 3 Qwen3-8B reference adapters\n\n"
        "Twelve original checkpoints for checking the interface on the development panel. "
        "The H100 confirmation grid trains six fresh paired seeds per arm.\n"
    )


def stage(args, folder):
    if args.kind == "base":
        for name, expected in weights.ASSETS["base_sha256"].items():
            source = args.source / name
            weights.checked(source, expected)
            copy_or_link(source, folder / name)
        for name in ("LICENSE", "README.md", "configuration.json"):
            copy_or_link(args.source / name, folder / name)
    elif args.kind == "reference":
        stage_round3(args.source, folder)
    else:
        if weights.missing(args.source):
            raise ValueError("The adapter release requires all 24 freshly trained and verified fits")
        for arm in weights.ARM_CORPUS:
            for seed in weights.SEEDS:
                alias = f"{arm}_s{seed}"
                src = weights.model_dir(args.source, arm, seed) / "adapter"
                dest = folder / "adapters" / alias / "adapter"
                copy_or_link(src / "adapter_model.safetensors", dest / "adapter_model.safetensors")
                config = json.loads((src / "adapter_config.json").read_text())
                config["base_model_name_or_path"] = weights.ASSETS["base_id"]
                weights.write_json(dest / "adapter_config.json", config)
        (folder / "README.md").write_text("# Adaptive-NSP v2 matched fits\n\n"
            "Twenty-four PEFT LoRA adapters for Qwen/Qwen3-8B, grouped by training text and paired seed. "
            "Load the base revision and adapter identified in weights.json.\n")
    files = {p.relative_to(folder).as_posix(): {"sha256": weights.sha(p), "bytes": p.stat().st_size}
             for p in sorted(folder.rglob("*")) if p.is_file()}
    record = {"experiment": weights.DESIGN["id"], "kind": args.kind, "base": weights.ASSETS["base_id"],
              "base_revision": weights.DESIGN["training"]["base_revision_modelscope"], "files": files}
    weights.write_json(folder / "weights.json", record)
    return files | {"weights.json": {"sha256": weights.sha(folder / "weights.json"),
                                     "bytes": (folder / "weights.json").stat().st_size}}


def publish(args, folder, files):
    from modelscope_hub import HubApi
    api = HubApi(endpoint="https://modelscope.cn")
    repo = PROJECT_REPO
    if args.owner and args.owner != repo.split("/")[0]:
        raise ValueError("This publisher targets lzhzju/nsp-exp")
    if not api.whoami().username:
        raise ValueError("Sign in with a ModelScope account that can write to the project")
    info = api.get_repo(repo, "model")
    if info.visibility != 1 and str(info.visibility).lower() not in ("private", "1"):
        raise ValueError("Expected a private project repository")
    prefix = f"rounds/{args.round_id}/v{args.version}/{args.kind}"

    def tree(revision):
        items = api.list_repo_files(repo, "model", revision=revision, recursive=True)
        return {item.path.removeprefix(prefix + "/"): item for item in items
                if not item.is_dir and item.path.startswith(prefix + "/")}

    def verified(item, local, revision):
        if item.size != local["bytes"]:
            return False
        lfs = item.lfs if isinstance(item.lfs, dict) else {}
        digest = str(item.sha256 or lfs.get("sha256") or lfs.get("oid") or "").removeprefix("sha256:")
        if digest:
            return digest == local["sha256"]
        with tempfile.TemporaryDirectory() as cache:
            path = api.download_file(repo, "model", item.path, revision=revision, local_dir=cache)
            return weights.sha(Path(path)) == local["sha256"]

    current = tree("master")
    if set(current) - set(files) - {".gitattributes"}:
        raise ValueError(f"Unexpected existing files at {prefix}. Choose a new version.")
    for name in current.keys() & files.keys():
        if not verified(current[name], files[name], "master"):
            raise ValueError(f"Published content differs at {prefix}/{name}. Choose a new version.")
    missing = sorted(files.keys() - current.keys())
    if missing:
        api.upload_folder(repo, "model", folder, path_in_repo=prefix, allow_patterns=missing,
                          use_cache=False, max_workers=4, disable_tqdm=True,
                          commit_message=f"Publish {prefix}")
    revision = next(r["Sha"] for r in api.list_repo_revisions(repo, "model") if r.get("Revision") == "master")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("No immutable remote revision")
    remote = tree(revision)
    for name, meta in files.items():
        if name not in remote or not verified(remote[name], meta, revision):
            raise ValueError(f"Remote file missing or unverified: {prefix}/{name}")
    receipt = {"repo": repo, "revision": revision, "path_prefix": prefix, "private": True, "files": files}
    weights.write_json(args.receipt, receipt)
    print(f"Verified {len(files)} remote files: https://modelscope.cn/models/{repo} at {revision}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("base", "reference", "adapters"))
    parser.add_argument("--source", required=True, type=Path, help="base directory, adaptive-nsp workspace for reference, or completed H100 fit bundle")
    parser.add_argument("--staging-parent", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--owner", default="lzhzju", help="expected destination owner")
    parser.add_argument("--round", dest="round_id", required=True, help="GitHub collaboration round, e.g. 02")
    parser.add_argument("--version", type=int, default=1, help="positive release version within the round")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:0[1-9]|[1-9][0-9]+)", args.round_id) or args.version < 1:
        parser.error("use a round such as 01 or 02 and a positive version")

    args.staging_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.staging_parent) as tmp:
        folder = Path(tmp)
        files = stage(args, folder)
        print(f"Verified {len(files)} local release files ({sum(v['bytes'] for v in files.values())} bytes)", flush=True)
        publish(args, folder, files)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError) as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        raise SystemExit(f"ModelScope publication failed: {type(error).__name__}, HTTP {status}.") from None
