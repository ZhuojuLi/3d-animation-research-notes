"""Enumerate the paired H100 grid and collect resumable, ungraded single-rollout patches."""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import fcntl
import hashlib
import json
import math
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from panel import digest

HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE / "design.json").read_text())


def cells(manifest, grid):
    if (manifest.get("experiment") != DESIGN["id"] or
            manifest.get("design_sha256") != digest(HERE / "design.json")):
        raise ValueError("Manifest belongs to a different experimental design")
    spec = DESIGN["primary"]
    if grid == "dev":
        rows, seeds = manifest["dev"], DESIGN["calibration"]["dev_seeds"]
    elif grid == "primary":
        rows, seeds = manifest["primary"], DESIGN["paired_training_seeds"]
    elif grid == "repeat":
        selected = set(manifest["repeat_ids"])
        rows = [r for r in manifest["primary"] if r["instance_id"] in selected]
        if len(rows) != len(selected) or len(rows) != len(manifest["repeat_ids"]):
            raise ValueError("Repeat IDs must be unique members of the frozen test panel")
        seeds = DESIGN["repeat"]["seeds"]
    else:
        raise ValueError(f"Unknown grid: {grid}")
    ids = [r["instance_id"] for r in rows]
    if not rows or len(set(ids)) != len(ids):
        raise ValueError("Empty panel or duplicate instance IDs")
    # Keep branch order reproducible in the independent repeat, including its seed subset.
    panel = manifest["dev"] if grid == "dev" else manifest["primary"]
    index = {r["instance_id"]: i for i, r in enumerate(panel)}
    arms = spec["arm_ids"]
    for row in rows:
        issue_idx = index[row["instance_id"]]
        for seed in seeds:
            seed_idx = DESIGN["paired_training_seeds"].index(seed)
            offset = (issue_idx + seed_idx) % len(arms)
            for arm in arms[offset:] + arms[:offset]:
                order = list(spec["test_histories"])
                if (issue_idx + seed_idx + arms.index(arm)) % 2:
                    order.reverse()
                for history in order:
                    yield row, arm, seed, history


def row_path(output, instance_id, arm, seed, history):
    key = hashlib.sha256(instance_id.encode()).hexdigest()
    return output / "episodes" / f"{arm}_s{seed}" / key / f"{history}.json"


def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf8"
    ) as f:
        tmp = Path(f.name)
        try:
            json.dump(obj, f, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    os.replace(tmp, path)


@contextlib.contextmanager
def output_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        yield


def registered_models(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url.rstrip("/") + "/models", timeout=15) as r:
        return {m["id"] for m in json.load(r)["data"]}


def precheck(manifest_path, bundle, grid, jobs, endpoints, out, preflight, service):
    weights = {}
    for _, arm, seed, _ in jobs:
        alias = f"{arm}_s{seed}"
        if alias not in weights:
            folder = bundle / "adapters" / alias / "adapter"
            weights[alias] = {
                name: digest(folder / name)
                for name in ("adapter_model.safetensors", "adapter_config.json")
            }
    for url in endpoints:
        missing = set(weights) - registered_models(url)
        if missing:
            raise ValueError(f"{url} is missing {sorted(missing)}")
    sources = [
        HERE / name
        for name in ("design.json", "campaign.py", "live_backend.py", "rollout.py", "inspection_files.py", "serve.py", "campaign_score.py", "statistics_paired.py", "panel.py")
    ]
    sources.extend((HERE / "training/thought_proj").glob("*.py"))
    metadata = dict(
        manifest_sha256=digest(manifest_path),
        grid=grid,
        preflight=preflight, service=service,
        weights=weights,
        base_config_sha256=digest(bundle / "base/config.json"),
        source_sha256={str(p.relative_to(HERE)): digest(p) for p in sources},
        design=DESIGN["per_episode"],
        n_expected=len(jobs),
    )
    with output_lock(out / ".metadata.lock"):
        path = out / "run.json"
        if path.exists():
            if json.loads(path.read_text()) != metadata:
                raise ValueError(
                    "Run identity changed; use a different output directory"
                )
        else:
            atomic_json(path, metadata)


def verify_pair(rows, issue_id, arm, seed, order):
    from rollout import trace_digest

    shared = ("shared_turn0_sha256", "post_turn0_patch_sha256", "logical_repo_path", "branch_order")
    reference = rows[order[0]]
    for history in order:
        r = rows[history]
        if ((r["instance_id"], r["arm"], r["seed"], r["history_mode"]) != (issue_id, arm, seed, history)
                or r["branch_order"] != list(order)
                or not isinstance(r["logical_repo_path"], str) or not r["logical_repo_path"].startswith("/testbed")
                or r["patch_sha256"] != hashlib.sha256(r["patch"].encode()).hexdigest()
                or r["shared_turn0_sha256"] != trace_digest(r["turns"][0] if r["turns"] else None)
                or any(r[k] != reference[k] for k in shared)):
            raise ValueError(f"Invalid forked record for {issue_id}/{arm}/{seed}/{history}")


def collect(pair, endpoint, output):
    from live_backend import LiveRepository
    from rollout import VLLMGenerator, run_fork_pair

    issue, arm, seed, order = pair
    iid = issue["instance_id"]
    directory = row_path(output, iid, arm, seed, order[0]).parent
    error_path = directory.with_suffix(".error.json")
    key = dict(instance_id=iid, arm=arm, seed=seed)
    decode_seed = int.from_bytes(hashlib.sha256(f"{seed}:{iid}".encode()).digest()[:4], "big") % (2**31)
    with output_lock(directory.with_suffix(".lock")):
        if directory.exists():
            records = {h: json.loads((directory / f"{h}.json").read_text()) for h in order}
            verify_pair(records, iid, arm, seed, order)
            return
        started = time.monotonic()
        try:
            with LiveRepository(issue) as box:
                records = run_fork_pair(issue["problem_statement"], box,
                                        VLLMGenerator(endpoint, f"{arm}_s{seed}", decode_seed), order)
            for record in records.values():
                record.update(key, repo_family=issue["repo_family"], decode_seed=decode_seed,
                              pair_elapsed_seconds=round(time.monotonic() - started, 3))
            verify_pair(records, iid, arm, seed, order)
            # Publishing the directory exposes both histories at once. A failed attempt
            # never mixes a saved branch with a freshly sampled first turn on resume.
            with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
                stage = Path(tmp) / "pair"
                for history in order:
                    atomic_json(stage / f"{history}.json", records[history])
                os.replace(stage, directory)
            error_path.unlink(missing_ok=True)
        except Exception as exc:
            atomic_json(error_path, {**key, "branch_order": order, "error": str(exc)})
            raise


def run(a, jobs):
    payload = json.loads(a.endpoints_file.read_text())
    urls = payload["endpoints"]
    service = {"vllm_version": payload["vllm_version"], "devices": payload["devices"],
               "inflight_per_gpu": a.inflight_per_gpu, "endpoints": urls,
               "replica_arguments": payload["replica_arguments"]}
    urls = [url.strip().rstrip("/") for url in urls]
    if (
        not urls
        or len(set(urls)) != len(urls)
        or not all(s.endswith("/v1") for s in urls)
    ):
        raise ValueError("Expected unique vLLM endpoint(s) ending in /v1")
    receipt = json.loads(a.preflight.read_text())
    if (receipt.get("manifest_sha256") != digest(a.manifest) or
            not {r[0]["instance_id"] for r in jobs} <= set(receipt.get("instances", [])) or
            receipt.get("reference_resolved") != len(receipt.get("instances", [])) or
            receipt.get("noop_resolved") != 0):
        raise ValueError("Preflight does not cover the exact frozen panel")
    if a.inflight_per_gpu < 1:
        raise ValueError("inflight-per-gpu must be positive")
    precheck(a.manifest, a.bundle, a.grid, jobs, urls, a.out, receipt, service)
    errors = 0
    with contextlib.ExitStack() as stack:
        pools = [
            stack.enter_context(
                concurrent.futures.ThreadPoolExecutor(max_workers=a.inflight_per_gpu)
            )
            for _ in urls
        ]
        devices = {iid: i % len(urls) for i, iid in enumerate(sorted({j[0]["instance_id"] for j in jobs}))}
        # Replays use the primary assignment, even though they select fewer issues.
        if a.grid == "repeat":
            all_ids = sorted(r["instance_id"] for r in json.loads(a.manifest.read_text())["primary"])
            devices = {iid: i % len(urls) for i, iid in enumerate(all_ids)}
        tasks = []
        for j in range(0, len(jobs), 2):
            first, second = jobs[j:j + 2]
            if first[:3] != second[:3] or {first[3], second[3]} != {"preserve", "strip"}:
                raise ValueError("Each scheduling unit must include both histories of one task, fit and seed")
            issue, arm, seed, history = first
            gpu = devices[issue["instance_id"]]
            pair = (issue, arm, seed, (history, second[3]))
            tasks.append(pools[gpu].submit(collect, pair, urls[gpu], a.out))
        for i, task in enumerate(concurrent.futures.as_completed(tasks), start=1):
            try:
                task.result()
            except Exception as exc:
                errors += 1
                if errors <= 4:
                    print(f"infrastructure error: {exc}", file=sys.stderr)
            if i % 50 == 0 or i == len(tasks):
                print(
                    f"{i}/{len(tasks)} shared-turn pairs processed, {errors} infrastructure errors",
                    flush=True,
                )
    if errors:
        raise SystemExit(
            "Run incomplete: inspect *.error.json and resume with the same command."
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="command", required=True)
    for name in ("grid", "run"):
        cmd = cmds.add_parser(name)
        cmd.add_argument("--manifest", type=Path, required=True)
        cmd.add_argument("--grid", choices=["dev", "primary", "repeat"], required=True)
        if name == "run":
            cmd.add_argument("--bundle", required=True, type=Path)
            cmd.add_argument("--out", required=True, type=Path)
            cmd.add_argument("--preflight", required=True, type=Path, help="verified.json for this manifest")
            cmd.add_argument("--inflight-per-gpu", type=int, default=4)
            cmd.add_argument("--endpoints-file", type=Path, required=True)
    cal = cmds.add_parser("calibrate")
    cal.add_argument("--dev-manifest", type=Path, required=True, help="original frozen development and candidate pool")
    cal.add_argument("--dev-summary", type=Path, required=True, help="Officially graded dev summary.json")
    cal.add_argument(
        "--gpu-hours",
        type=float,
        required=True,
        help="Allocated cards × elapsed pilot wall hours",
    )
    a = p.parse_args()
    if a.command == "calibrate":
        summary = json.loads(a.dev_summary.read_text())
        dev = json.loads(a.dev_manifest.read_text())
        if summary["identity"]["manifest_sha256"] != digest(a.dev_manifest):
            p.error("Development summary does not match the frozen candidate pool")
        completed = summary["episodes"]
        if completed != len(list(cells(dev, "dev"))):
            p.error("Incomplete measured development grid")
        if summary["identity"]["grid"] != "dev" or completed <= 0 or not math.isfinite(a.gpu_hours) or a.gpu_hours <= 0:
            p.error("Use positive measured graded development episodes and allocated GPU-hours")
        spec = DESIGN["primary"]
        per_issue = len(spec["arm_ids"]) * len(spec["test_histories"]) * len(DESIGN["paired_training_seeds"])
        rate = completed / a.gpu_hours
        budget = DESIGN["gpu_hours"]["primary"]
        n = min(spec["target_issues"], dev["eligible_test_issues"], math.floor(budget * rate * DESIGN["calibration"]["throughput_discount"] / per_issue))
        n = n // spec["block"] * spec["block"]
        print(json.dumps(dict(dev_manifest_sha256=summary["identity"]["manifest_sha256"],
                              dev_summary_sha256=digest(a.dev_summary), allocated_gpu_hours=a.gpu_hours,
                              graded_dev_episodes=completed, episodes_per_gpu_hour=rate, primary_count=n,
                              eligible_for_confirmation=(n >= spec["min_issues"] and dev["eligible_test_families"] >= spec["min_families"]), episodes=n * per_issue)))
        return
    jobs = list(cells(json.loads(a.manifest.read_text()), a.grid))
    if a.command == "grid":
        print(
            json.dumps(
                dict(
                    grid=a.grid,
                    episodes=len(jobs), shared_turn0_pairs=len(jobs) // 2,
                    issues=len({r[0]["instance_id"] for r in jobs}),
                    aliases=sorted({f"{a}_s{s}" for _, a, s, _ in jobs}),
                )
            )
        )
    else:
        run(a, jobs)


if __name__ == "__main__":
    main()
