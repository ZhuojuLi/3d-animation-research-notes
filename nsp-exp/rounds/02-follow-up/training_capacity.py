"""Estimate complete paired Qwen3-8B training grids from measured node throughput."""
import argparse
import json
import math

ARMS = 4
SEEDS = 6
EPOCHS = 3
SMALL = 128
LARGE = (256, 384, 512, 768, 1024, 1536, 2048)


def estimate(available, input_tokens, train_tokens_per_s, projected_trajs_per_h, overhead_h):
    results = []
    for large in LARGE:
        if large > available:
            break
        serialized = (SMALL + large) * ARMS * SEEDS * EPOCHS * input_tokens
        projection_h = large / projected_trajs_per_h
        training_h = serialized / train_tokens_per_s / 3600
        wall_h = projection_h + training_h + overhead_h
        results.append({
            "trajectory_counts": [SMALL, large],
            "fits": 2 * ARMS * SEEDS,
            "estimated_input_tokens": serialized,
            "projection_h": round(projection_h, 2),
            "sft_h": round(training_h, 2),
            "node_h": round(wall_h, 2),
            "allocated_gpu_h": round(8 * wall_h, 2),
            "within_48h": wall_h <= 48,
        })
    best = next((row for row in reversed(results) if row["within_48h"]), None)
    return {"selected": best, "complete_grids": results}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--available", type=int, required=True, help="eligible paired trajectories after joint data checks")
    p.add_argument("--input-tokens", type=int, required=True, help="upper planning tokens per trajectory per epoch")
    p.add_argument("--train-tokens-per-s", type=float, required=True, help="aggregate measured effective tokens/s across eight GPUs")
    p.add_argument("--projected-trajs-per-h", type=float, required=True, help="measured trajectories/hour including all rewrite scoring and retries")
    p.add_argument("--overhead-h", type=float, default=7, help="setup, pilot, offline evaluation and closeout wall hours")
    args = p.parse_args()
    if (args.available < 0 or args.input_tokens <= 0
            or not all(math.isfinite(v) and v > 0
                       for v in (args.train_tokens_per_s, args.projected_trajs_per_h, args.overhead_h))
            or args.overhead_h >= 48):
        p.error("provide positive finite rates, valid available data and overhead below 48 hours")
    print(json.dumps(estimate(**vars(args)), indent=2))
