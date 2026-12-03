"""Stage the pinned Qwen base, bundled training corpora or Round 3 reference adapters."""
import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from training.weights import ASSETS, DESIGN, checked


CORPORA_ARCHIVE = ASSETS["corpus_archive"]["filename"]


def check_corpus_archive(path):
    if path.stat().st_size != ASSETS["corpus_archive"]["bytes"]:
        raise ValueError("Corpus archive size differs from its registered size")
    checked(path, ASSETS["corpus_archive"]["sha256"])


def download_corpora(bundle, local_archive=None):
    archive = local_archive if local_archive is not None else Path(__file__).resolve().with_name(CORPORA_ARCHIVE)
    check_corpus_archive(archive)
    expected = {f"{key}.jsonl": spec["sha256"] for key, spec in ASSETS["corpora"].items()}
    bundle.mkdir(parents=True, exist_ok=True)
    dest = bundle / "corpora"
    with (bundle / ".corpora.lock").open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            raise ValueError(f"Expected a local corpora directory at {dest}")
        missing = []
        for name, digest in expected.items():
            path = dest / name
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f"Expected a regular corpus file at {path}")
            if path.exists():
                checked(path, digest)
            else:
                missing.append(name)
        if missing:
            with TemporaryDirectory(dir=bundle) as temp:
                stage = Path(temp) / "corpora"
                stage.mkdir(mode=0o700)
                with tarfile.open(archive, "r:gz") as pack:
                    members = pack.getmembers()
                    if (sorted(m.name for m in members) != sorted(f"corpora/{n}" for n in expected)
                            or not all(m.isreg() for m in members)):
                        raise ValueError("Expected exactly the four regular training and validation files")
                    for name, digest in expected.items():
                        path = stage / name
                        with pack.extractfile(f"corpora/{name}") as source, path.open("xb") as out:
                            os.fchmod(out.fileno(), 0o600)
                            shutil.copyfileobj(source, out)
                        checked(path, digest)
                if dest.exists():
                    # Keep existing verified inputs and publish only complete, checked additions.
                    for name in missing:
                        os.link(stage / name, dest / name)
                else:
                    stage.rename(dest)
    print(f"Verified the four Round 3 training and validation files at {dest}")


def download_reference(bundle):
    receipt = json.loads(Path(__file__).with_name("modelscope-round3-reference.json").read_text())
    expected = {
        f"adapters/{arm}_s{seed}/adapter/{name}"
        for arm in DESIGN["primary"]["arm_ids"]
        for seed in (42, 123, 777)
        for name in ("adapter_config.json", "adapter_model.safetensors")
    } | {"README.md", "weights.json"}
    files = receipt["files"]
    if set(files) != expected or not re.fullmatch(r"[0-9a-f]{40}", receipt["revision"]):
        raise ValueError("Expected a pinned release with twelve complete reference adapters")

    def verify(folder):
        for name, meta in files.items():
            path = folder / name
            if path.stat().st_size != meta["bytes"]:
                raise ValueError(f"Wrong size for reference file {name}")
            checked(path, meta["sha256"])

    bundle.mkdir(parents=True, exist_ok=True)
    dest = bundle / "reference"
    if dest.exists():
        verify(dest)
    else:
        with TemporaryDirectory(dir=bundle) as temp:
            stage = Path(temp) / "reference"
            subprocess.run(["ms-hub", "download", receipt["repo"], "--revision", receipt["revision"],
                            "--local-dir", str(stage), "--include", *sorted(files)], check=True)
            verify(stage)
            stage.rename(dest)
    print(f"Verified twelve Round 3 reference adapters at {dest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source", choices=("project", "official"), default="project")
    mode.add_argument("--reference-adapters", action="store_true",
                      help="download archived development references under bundle/reference")
    mode.add_argument("--corpora", action="store_true",
                      help="install the four verified JSONLs from the archive bundled with this checkout")
    mode.add_argument("--corpora-archive", type=Path, metavar="PATH",
                      help="install the four verified JSONLs from an explicit archive path")
    args = parser.parse_args()
    if args.corpora or args.corpora_archive is not None:
        try:
            download_corpora(args.bundle.resolve(), args.corpora_archive)
        except (OSError, ValueError, tarfile.TarError) as error:
            parser.exit(1, f"{error}\n")
        return
    if args.reference_adapters:
        download_reference(args.bundle.resolve())
        return
    dest = args.bundle.resolve() / "base"
    if args.source == "project":
        receipt = json.loads(Path(__file__).with_name("modelscope-base.json").read_text())
        repo, revision = receipt["repo"], receipt["revision"]
    else:
        repo, revision = ASSETS["base_id"], DESIGN["training"]["base_revision_modelscope"]
    subprocess.run(["ms-hub", "download", repo, "--revision", revision, "--local-dir", str(dest)], check=True)
    for name, expected in ASSETS["base_sha256"].items():
        checked(dest / name, expected)
    print(f"Verified {ASSETS['base_id']} at {dest}")


if __name__ == "__main__":
    main()
