"""Count potential new tasks before human review and official container preflight."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
SHARDS = {
    "test": "a7f7fc68f2f0e43a692a904687f0a6f6c1915aa840284fc73ef7efc62ce4c3dd",
    "full0": "52fb04726a37c6fee8f2b333848dc2dcdd80cd2837b61f83fdf4e189e566b454",
    "full1": "b8cd02f881baf1621b6ed17a2980f82a002d7e895c45c8653b0b696467dbf72e",
}
ALIASES = {"meta-llama/llama-stack": "llamastack/llama-stack"}


def family(name):
    name = name.strip().lower()
    return ALIASES.get(name, name)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def intake(test, full):
    paths = dict(zip(SHARDS, [test, *full], strict=True))
    tables = {}
    for key, path in paths.items():
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHARDS[key]:
                raise ValueError(f"Unexpected dataset shard {path}")
        tables[key] = pq.read_table(path, columns=["instance_id", "repo", "problem_statement"]).to_pylist()
    excluded = json.loads((ROOT / "exclusions.json").read_text())
    index = json.loads((ROOT / "results/h100-r3-20261204/test-panel-index.json").read_text())
    blocked = {family(f) for f in excluded["repository_families"]}
    blocked.update(family(row["repo_family"]) for row in index["dev"])
    old_primary = {family(row["repo_family"]) for row in index["primary"]}
    seen_ids = {row["instance_id"].lower() for row in tables["test"]}
    seen_ids.update(x.lower() for x in excluded["historical_instance_ids"])
    seen_texts = set(excluded["historical_user_text_sha256"])
    seen_texts.update(digest(" ".join(row["problem_statement"].lower().split())) for row in tables["test"])
    groups = {"new_family": Counter(), "round1_primary_family": Counter()}
    rows = tables["full0"] + tables["full1"]
    for row in sorted(rows, key=lambda r: r["instance_id"]):
        iid = row["instance_id"].lower()
        text_hash = digest(" ".join(row["problem_statement"].lower().split()))
        repo = family(row["repo"])
        if iid in seen_ids or text_hash in seen_texts or repo in blocked:
            continue
        seen_ids.add(iid)
        seen_texts.add(text_hash)
        group = "round1_primary_family" if repo in old_primary else "new_family"
        groups[group][repo] += 1
    return {
        "dataset_revision": "babb27e45e072219195db7a744bbf0d3c1a36e56",
        "shard_sha256": SHARDS, "full_rows": len(rows), "old_test_rows": len(tables["test"]),
        "stage": "metadata_only_before_scope_review_alias_review_and_gold_noop_preflight",
        "groups": {k: {"issues": sum(v.values()), "families": len(v)} for k, v in groups.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--full", type=Path, nargs=2, required=True, metavar=("SHARD0", "SHARD1"))
    args = parser.parse_args()
    print(json.dumps(intake(args.test, args.full), indent=2))
