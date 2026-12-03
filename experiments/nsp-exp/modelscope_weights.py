"""Download the pinned Qwen base or the twelve archived Round 3 reference adapters."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from training.weights import ASSETS, DESIGN, checked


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
    args = parser.parse_args()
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
