"""Size Round 02 in complete eight-issue blocks using end-to-end node time."""
import argparse
import json
import math
from pathlib import Path

ROUND = Path(__file__).resolve().parent
TIMINGS = ROUND.parents[1] / "results/h100-r3-20261204"
HISTORIES = 2
SEEDS = 6
BLOCK = 8


def seconds_per_episode(grid):
    directory = TIMINGS / (grid + "-run")
    seconds = json.loads((directory / "timing.json").read_text())["total_wall_seconds"]
    episodes = json.loads((directory / "summary.json").read_text())["episodes"]
    return seconds / episodes


def schedule(*, fresh, seen, eight, sixteen, setup, reserve, hours, extra_seeds, arms=6):
    rates = {grid: seconds_per_episode(grid) for grid in ("primary", "dev", "repeat")}
    remaining = hours - setup - reserve
    blocks = []
    def add(name, issues, seed_count, interfaces, cap, grid="primary", fixed=False):
        nonlocal remaining
        per_block = BLOCK * arms * seed_count * HISTORIES * interfaces
        block_hours = per_block * rates[grid] * (eight if cap == 8 else sixteen) / 3600
        count = min(issues // BLOCK, math.floor((remaining + 1e-9) / block_hours))
        if fixed and count < issues // BLOCK:
            raise ValueError("Insufficient time for paired pilot and closeout")
        if count > 0:
            remaining -= count * block_hours
            blocks.append(dict(stage=name, issues=count*BLOCK, episodes=count*per_block,
                               wall_h=round(count*block_hours, 3)))
        return count * BLOCK

    add("dev8", 8, 2, 2, 8, "dev", True)
    add("dev16", 8, 2, 2, 16, "dev", True)
    # Reserve a clean repeat on an already evaluated fixed prefix of the old panel.
    old_floor = add("old8_core", 32, SEEDS, 2, 8)
    add("repeat8", old_floor, 2, 2, 8, "repeat")
    new = add("fresh8", min(fresh, 128), SEEDS, 2, 8)
    old = old_floor
    if old_floor == 32:
        old += add("old8_rest", 112-old_floor, SEEDS, 2, 8)
    long_b = add("old16_B", old, SEEDS, 1, 16)
    long_a = add("old16_A_paired", min(24, long_b), SEEDS, 1, 16)
    # Additional fresh blocks are a prospectively ordered, separate replication cohort.
    if new == 128:
        add("fresh8_replication", min(64, fresh-new), SEEDS, 2, 8)
    add("seen_family_new_issue8", min(128, seen), SEEDS, 2, 8)
    add("old16_A_extension", long_b-long_a, SEEDS, 1, 16)
    if extra_seeds and remaining >= 1:
        before = len(blocks)
        remaining -= 1  # 36 additional fits, provisioning and identity checks.
        add("old8_new_training_seeds", old, SEEDS, 2, 8)
        if len(blocks) == before:
            remaining += 1
        else:
            blocks.insert(before, dict(stage="new_seed_fits", issues=0, episodes=0, wall_h=1))
    used = hours - remaining
    return dict(arms=arms, stages=blocks, episodes=sum(b["episodes"] for b in blocks),
                setup_h=setup, closeout_h=reserve, planned_node_h=round(used,3),
                allocated_gpu_h=round(8*used,2), unassigned_h=round(remaining,3))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arms", type=int, choices=[4, 6], default=6, help="four frozen arms if new controls fail their training audit")
    p.add_argument("--fresh", type=int, default=128, help="preflight-passing new-family issues, or planning assumption")
    p.add_argument("--seen", type=int, default=96, help="passing new issues in Round 01 primary families")
    p.add_argument("--eight", type=float, default=1.35, help="8-call wall time / corresponding Round 01 seconds per episode")
    p.add_argument("--sixteen", type=float, default=2.15, help="16-call wall time / corresponding Round 01 8-call time")
    p.add_argument("--setup", type=float, default=4.0, help="training, data, service and panel preparation hours")
    p.add_argument("--reserve", type=float, default=3.0, help="audit and recovery hours")
    p.add_argument("--hours", type=float, default=48, help="node wall-hour budget")
    p.add_argument("--extra-seeds", action="store_true", help="allow diagnostic fits after exhausting prior eligible work")
    args = p.parse_args()
    if (min(args.fresh, args.seen) < 0 or not all(math.isfinite(x) for x in
        (args.eight, args.sixteen, args.setup, args.reserve, args.hours)) or
        min(args.eight, args.sixteen, args.hours) <= 0 or min(args.setup,args.reserve) < 0 or
        args.hours > 48 or args.hours <= args.setup+args.reserve):
        p.error("invalid time, rate or panel size")
    try:
        result = schedule(**vars(args))
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
