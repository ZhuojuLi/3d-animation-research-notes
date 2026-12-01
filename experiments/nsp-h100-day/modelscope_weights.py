"""Stage and transfer the nine frozen Qwen3-8B PEFT adapters using ModelScope Hub."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import time

ASSETS = json.loads((Path(__file__).parent / "training" / "assets.json").read_text())
BASE = ASSETS["base_id"]
NAME = "nsp-h100-qwen3-8b-lora"
CARD = """# Native-Slot Projection experiment adapters

Nine PEFT LoRA checkpoints for the 8-H100 repository-repair comparison, with training
seeds 42, 123 and 777 for each of weighted NSP, short explanations and original traces.
Use [Qwen/Qwen3-8B](https://modelscope.cn/models/Qwen/Qwen3-8B) as the base model.
Each `adapters/<arm>_s<seed>/adapter/` directory is a standalone PEFT adapter.
`weights.json` records SHA-256 digests for the weight and configuration files.
Other training seeds and mixed-history policies are trained by the campaign code.
"""


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _stream_sha(f)


def _stream_sha(f):
    digest = hashlib.sha256()
    for chunk in iter(lambda: f.read(4 << 20), b""):
        digest.update(chunk)
    return digest.hexdigest()


def _dump(data):
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _manifest(root):
    entries = {}
    for name, record in sorted(ASSETS["reusable"].items()):
        directory = Path("adapters", name, "adapter")
        file = directory / "adapter_model.safetensors"
        config = directory / "adapter_config.json"
        for rel in (file, config):
            path = root / rel
            if not path.is_file() or path.is_symlink():
                raise ValueError(f"expected regular adapter file {rel}")
            entries[rel.as_posix()] = {"sha256": sha(path), "bytes": path.stat().st_size}
        if entries[file.as_posix()]["sha256"] != record["sha256"]["adapter/adapter_model.safetensors"]:
            raise ValueError("trained adapter mismatch: " + name)
        cfg = json.loads((root / config).read_text())
        if cfg["base_model_name_or_path"] != BASE:
            raise ValueError("expected portable base-model reference: " + name)
        cfg["target_modules"] = sorted(cfg["target_modules"])
        digest = hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if digest != ASSETS["portable_adapter_config_sha256"]:
            raise ValueError("frozen PEFT configuration mismatch: " + name)
    return {"format": 1, "base_model": BASE, "files": entries}


def verify(staged):
    staged = Path(staged)
    manifest = _manifest(staged)
    if json.loads((staged / "weights.json").read_text()) != manifest:
        raise ValueError("weights.json mismatch")
    if (staged / "README.md").read_text() != CARD:
        raise ValueError("model card mismatch")
    expected = {"README.md", "weights.json", *manifest["files"]}
    actual = {p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file() or p.is_symlink()}
    if actual != expected:
        raise ValueError("staging directory contains unexpected or missing files")
    return {k: sha(staged / k) for k in ("README.md", "weights.json")} | {
        k: v["sha256"] for k, v in manifest["files"].items()
    }


def stage(source, staged):
    source, staged = Path(source).resolve(), Path(staged).resolve()
    if staged.exists():
        verify(staged)
        return
    staged.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=staged.parent, prefix=".nsp-ms-stage-") as tmp:
        root = Path(tmp, "payload")
        for name in sorted(ASSETS["reusable"]):
            rel = Path("adapters", name, "adapter")
            dst, src = root / rel, source / rel
            dst.mkdir(parents=True)
            shutil.copyfile(src / "adapter_model.safetensors", dst / "adapter_model.safetensors")
            cfg = json.loads((src / "adapter_config.json").read_text())
            cfg["base_model_name_or_path"] = BASE
            (dst / "adapter_config.json").write_text(_dump(cfg))
        (root / "README.md").write_text(CARD)
        (root / "weights.json").write_text(_dump(_manifest(root)))
        root.rename(staged)


def _api():
    try:
        from modelscope_hub import HubApi
    except ImportError as exc:
        raise RuntimeError("install modelscope-hub==0.7.2, then use ms-hub login") from exc
    return HubApi(endpoint="https://modelscope.cn")


def _files(api, repo, revision):
    return {f.path: f for f in api.list_repo_files(repo, "model", revision=revision, recursive=True)
            if not f.is_dir}


def _check_remote(api, repo, rel, meta, expected_hash, expected_size, temp, revision):
    lfs = meta.lfs if isinstance(meta.lfs, dict) else {}
    server_hash = meta.sha256 or lfs.get("sha256") or lfs.get("oid")
    if meta.size == expected_size and server_hash and str(server_hash).removeprefix("sha256:") == expected_hash:
        return
    fresh = api.download_file(repo, "model", rel, local_dir=temp, revision=revision,
                              expected_sha256=expected_hash, force=True)
    if Path(fresh).stat().st_size != expected_size or sha(fresh) != expected_hash:
        raise ValueError(f"remote content mismatch: {repo}/{rel}")


def upload(staged, repo=None):
    staged = Path(staged).resolve()
    hashes = verify(staged)
    api = _api()
    try:
        username = api.whoami().username
    except Exception:
        # Do not interpolate HTTP headers, request objects, or credentials into logs.
        raise RuntimeError("no verified ModelScope login; run ms-hub login with a write token") from None
    if not username:
        raise RuntimeError("ModelScope login returned no username")
    repo = repo or f"{username}/{NAME}"
    if repo.split("/", 1)[0] != username or repo.count("/") != 1 or not repo.split("/")[1]:
        raise ValueError("use the authenticated user's private model repository")
    created = not api.repo_exists(repo, "model")
    if created:
        api.create_repo(repo, "model", visibility="private")
    info = api.get_repo(repo, "model")
    if info.private is False or not (info.private is True or str(info.visibility).lower() in ("private", "1")):
        raise ValueError("upload requires a verified private repository")
    remote = _files(api, repo, "master")
    extra = set(remote) - hashes.keys() - {".gitattributes", "configuration.json"}
    if extra:
        raise ValueError("existing repository contains unrelated files; choose a fresh repository")
    with tempfile.TemporaryDirectory(prefix="nsp-remote-check-") as tmp:
        missing = []
        for rel, expected in hashes.items():
            if rel not in remote or (created and rel == "README.md"):
                missing.append(rel)
            else:
                _check_remote(api, repo, rel, remote[rel], expected, (staged / rel).stat().st_size, Path(tmp), "master")
        if missing:
            api.upload_folder(repo, "model", staged, allow_patterns=sorted(missing),
                              use_cache=False, disable_tqdm=True, commit_message="Add verified Qwen3-8B experiment adapters")
        # Capture an immutable revision and verify its files, even if master advances later.
        for attempt in range(8):
            refs = api.list_repo_revisions(repo, "model")
            revision = next((r["Sha"] for r in refs if r.get("Revision") == "master" and r.get("Sha")), None)
            if revision:
                remote = _files(api, repo, revision)
                if hashes.keys() <= remote.keys():
                    break
            time.sleep(min(attempt + 1, 5))
        else:
            raise RuntimeError("remote master does not yet identify a complete snapshot")
        for rel, expected in hashes.items():
            _check_remote(api, repo, rel, remote[rel], expected, (staged / rel).stat().st_size, Path(tmp), revision)
    print(f"Verified {len(ASSETS['reusable'])} private adapters: https://modelscope.cn/models/{repo} at {revision}")



def download(repo, bundle, revision):
    api = _api()
    bundle = Path(bundle).resolve()
    bundle.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=bundle, prefix=".nsp-weights-download-") as tmp:
        payload = Path(tmp) / "payload"
        payload.mkdir()
        manifest_path = api.download_file(repo, "model", "weights.json", revision=revision, cache_dir=tmp)
        manifest = json.loads(Path(manifest_path).read_text())
        allowed = {
            f"adapters/{name}/adapter/{file}" for name in ASSETS["reusable"]
            for file in ("adapter_model.safetensors", "adapter_config.json")
        }
        if set(manifest.get("files", {})) != allowed or manifest.get("base_model") != BASE:
            raise ValueError("remote weights.json differs from the frozen adapter layout")
        for rel in sorted(allowed):
            expected = manifest["files"][rel]["sha256"]
            if rel.endswith(".safetensors") and expected != ASSETS["reusable"][rel.split("/")[1]]["sha256"]["adapter/adapter_model.safetensors"]:
                raise ValueError("remote model hash differs from the experiment: " + rel)
            candidate = bundle / rel
            if candidate.exists():
                if sha(candidate) != expected:
                    raise ValueError("conflicting local file: " + str(candidate))
                fetched = candidate
            else:
                fetched = api.download_file(repo, "model", rel, revision=revision, cache_dir=tmp,
                                            expected_sha256=expected)
            staged = payload / rel
            staged.parent.mkdir(parents=True, exist_ok=True)
            os.link(Path(fetched).resolve(), staged)
        if _manifest(payload) != manifest:
            raise ValueError("downloaded files failed frozen-content verification")
        for rel in sorted(allowed):
            dst = bundle / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(payload / rel, dst)
            except FileExistsError:
                if sha(dst) != manifest["files"][rel]["sha256"]:
                    raise ValueError("concurrent conflicting local file: " + str(dst))
    print(f"Verified {len(ASSETS['reusable'])} adapters in {bundle / 'adapters'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    build = cmds.add_parser("stage")
    build.add_argument("--bundle", type=Path, required=True, help="local campaign asset root")
    build.add_argument("--out", type=Path, required=True, help="dedicated ModelScope staging directory")
    chk = cmds.add_parser("verify")
    chk.add_argument("--staged", type=Path, required=True)
    send = cmds.add_parser("upload")
    send.add_argument("--staged", type=Path, required=True)
    send.add_argument("--repo", help="defaults to the authenticated user's nsp-h100-qwen3-8b-lora")
    fetch = cmds.add_parser("download")
    fetch.add_argument("--repo", required=True)
    fetch.add_argument("--bundle", required=True, type=Path)
    fetch.add_argument("--revision", default="master")
    args = parser.parse_args()
    if args.cmd == "stage":
        stage(args.bundle, args.out)
        print(f"Staged {len(ASSETS['reusable'])} adapters in {args.out}")
    elif args.cmd == "verify":
        print(f"Verified {len(verify(args.staged))} files")
    elif args.cmd == "upload":
        upload(args.staged, args.repo)
    else:
        download(args.repo, args.bundle, args.revision)


if __name__ == "__main__":
    main()
