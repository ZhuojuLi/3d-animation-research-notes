"""Stream one JSONL job per paired PRESERVE/STRIP fork for a budgeted Round 02 grid."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("v2_projection", "raw_teacher", "redist_projection", "legacy_raw",
        "redist_same_slots", "redist_same_slots_length")
SEEDS = (42, 123, 777, 2027, 4099, 8191)
EXTRA = (10007, 10009, 10037, 10039, 10061, 10067)


def order_key(value):
    return hashlib.sha256(("round02-v1|" + value).encode()).digest()


def ordered(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["repo_family"]].append(row)
    buckets = [sorted(groups[fam], key=lambda r: order_key(r["instance_id"]))
               for fam in sorted(groups, key=order_key)]
    return [bucket[i] for i in range(max(map(len, buckets), default=0)) for bucket in buckets if i < len(bucket)]


def jobs(plan, panel, selected):
    index = json.loads((ROOT / "results/h100-r3-20261204/test-panel-index.json").read_text())
    old, dev = ordered(index["primary"]), ordered(index["dev"])
    fresh, seen = ordered(panel.get("new_family", [])), ordered(panel.get("round1_primary_family", []))
    all_rows = old + dev + fresh + seen
    old_families = {r["repo_family"] for r in old}
    blocked = old_families | {r["repo_family"] for r in dev}
    blocked.update(json.loads((ROOT / "exclusions.json").read_text())["repository_families"])
    if (len({r["instance_id"] for r in all_rows}) != len(all_rows)
        or any(r["repo_family"] in blocked for r in fresh)
        or any(r["repo_family"] not in old_families for r in seen)):
        raise ValueError("Duplicate issue or invalid family split")
    if plan["arms"] not in (4,6):
        raise ValueError("Expected four or six arms")
    arms = ARMS[:plan["arms"]]
    stages = {s["stage"]:s for s in plan["stages"]}
    if selected and selected not in stages:
        raise ValueError(f"Stage unavailable in this schedule: {selected}")
    refs = {
        "dev8": (dev, 0, (42,2027), "AB", 8), "dev16": (dev, 0, (42,2027), "AB", 16),
        "old8_core": (old, 0, SEEDS, "AB", 8), "old8_rest": (old, 32, SEEDS, "AB", 8),
        "repeat8": (old, 0, (42,2027), "AB", 8), "fresh8": (fresh, 0, SEEDS, "AB", 8),
        "fresh8_replication": (fresh, 128, SEEDS, "AB", 8),
        "seen_family_new_issue8": (seen, 0, SEEDS, "AB", 8),
        "old16_B": (old, 0, SEEDS, "B", 16), "old16_A_paired": (old, 0, SEEDS, "A", 16),
        "old16_A_extension": (old, stages.get("old16_A_paired", {}).get("issues",0), SEEDS, "A", 16),
        "old8_new_training_seeds": (old, 0, EXTRA, "AB", 8),
    }
    grids = []
    for name, stage in stages.items():
        if name == "new_seed_fits" or (selected and name != selected):
            continue
        rows, offset, seeds, interfaces, calls = refs[name]
        subset = rows[offset:offset+stage["issues"]]
        if (len(subset) != stage["issues"]
            or len(subset)*len(seeds)*len(arms)*len(interfaces)*2 != stage["episodes"]):
            raise ValueError(f"Panel or expected episode count does not cover {name}")
        grids.append((name, subset, offset, seeds, interfaces, calls))
    for name, rows, offset, seeds, interfaces, calls in grids:
        for i,row in enumerate(rows, offset):
            for j,seed in enumerate(seeds):
                shift = (i+j) % len(arms)
                for k,arm in enumerate(arms[shift:]+arms[:shift]):
                    for backend in (interfaces if (i+j+k)%2 == 0 else interfaces[::-1]):
                        history = ["preserve","strip"]
                        if (i+j+k+(backend=="B"))%2:
                            history.reverse()
                        yield dict(stage=name, instance_id=row["instance_id"], repo_family=row["repo_family"],
                                   arm=arm, seed=seed, interface=backend, call_cap=calls,
                                   total_token_cap=8192, turn_token_cap=2048, branch_order=history,
                                   gpu=(i+j)%8)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("schedule", type=Path, help="JSON produced by capacity.py")
    p.add_argument("--panel", type=Path, help="preflight-approved new_family and round1_primary_family lists")
    p.add_argument("--stage", help="restrict output to one scheduled stage")
    a = p.parse_args()
    try:
        for job in jobs(json.loads(a.schedule.read_text()), json.loads(a.panel.read_text()) if a.panel else {}, a.stage):
            print(json.dumps(job, separators=(",", ":")))
    except ValueError as exc:
        p.error(str(exc))
