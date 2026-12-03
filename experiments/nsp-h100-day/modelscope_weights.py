"""Download the pinned public Qwen base into the fresh confirmation bundle."""
import argparse
import json
import subprocess
from pathlib import Path

from training.weights import ASSETS, DESIGN, checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--source", choices=("project", "official"), default="project")
    args = parser.parse_args()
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
