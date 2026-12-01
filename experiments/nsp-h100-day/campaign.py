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
    spec = DESIGN["mixed_history_control" if grid == "mixed" else "primary"]
    seeds = DESIGN["paired_training_seeds"]
    if grid == "dev":
        rows, seeds = manifest["dev"], seeds[:3]
    else:
        rows = manifest["primary"]
        if grid == "mixed":
            selected = set(manifest["mixed_ids"])
            rows = [r for r in rows if r["instance_id"] in selected]
            if len(rows) != len(selected):
                raise ValueError("Mixed panel contains unknown or repeated test IDs")
    ids = [r["instance_id"] for r in rows]
    if not rows or len(set(ids)) != len(ids):
        raise ValueError("Empty panel or duplicate instance IDs")
    for seed in seeds:
        for arm in spec["arm_ids"]:
            for history in spec["test_histories"]:
                for row in rows:
                    yield row, arm, seed, history


def row_path(output, instance_id, arm, seed, history):
    key = hashlib.sha256(instance_id.encode()).hexdigest()
    return output / "episodes" / f"{arm}_s{seed}" / history / f"{key}.json"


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


def precheck(manifest_path, bundle, grid, jobs, endpoints, out):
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
        for name in ("design.json", "campaign.py", "live_backend.py", "rollout.py")
    ]
    sources.extend((HERE / "training/thought_proj").glob("*.py"))
    metadata = dict(
        manifest_sha256=digest(manifest_path),
        grid=grid,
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


def collect(job, endpoint, output):
    from live_backend import LiveRepository
    from rollout import VLLMGenerator, run_episode

    issue, arm, seed, history = job
    iid = issue["instance_id"]
    key = dict(instance_id=iid, arm=arm, seed=seed, history_mode=history)
    path = row_path(output, iid, arm, seed, history)
    with output_lock(path.with_suffix(".lock")):
        if path.exists():
            result = json.loads(path.read_text())
            if (
                any(result[k] != v for k, v in key.items())
                or result["patch_sha256"]
                != hashlib.sha256(result["patch"].encode()).hexdigest()
            ):
                raise ValueError(f"Invalid completed cell at {path}")
            return
        # Same decoding seed across arms and histories on each paired issue and fit.
        decode_seed = int.from_bytes(
            hashlib.sha256(f"{seed}:{iid}".encode()).digest()[:4], "big"
        ) % (2**31)
        started = time.monotonic()
        try:
            with LiveRepository(issue) as box:
                result = run_episode(
                    issue["problem_statement"],
                    history,
                    box,
                    VLLMGenerator(endpoint, f"{arm}_s{seed}", decode_seed),
                )
            result.update(
                key,
                repo_family=issue["repo_family"],
                decode_seed=decode_seed,
                elapsed_seconds=round(time.monotonic() - started, 3),
            )
            atomic_json(path, result)
            path.with_suffix(".error.json").unlink(missing_ok=True)
        except Exception as exc:
            atomic_json(path.with_suffix(".error.json"), {**key, "error": str(exc)})
            raise


def run(a, jobs):
    if a.endpoints_file:
        payload = json.loads(a.endpoints_file.read_text())
        urls = payload["endpoints"] if isinstance(payload, dict) else payload
    else:
        urls = a.endpoints.split(",")
    urls = [url.strip().rstrip("/") for url in urls]
    if (
        not urls
        or len(set(urls)) != len(urls)
        or not all(s.endswith("/v1") for s in urls)
    ):
        raise ValueError("Expected unique vLLM endpoint(s) ending in /v1")
    if a.inflight_per_gpu < 1:
        raise ValueError("inflight-per-gpu must be positive")
    precheck(a.manifest, a.bundle, a.grid, jobs, urls, a.out)
    errors = 0
    with contextlib.ExitStack() as stack:
        pools = [
            stack.enter_context(
                concurrent.futures.ThreadPoolExecutor(max_workers=a.inflight_per_gpu)
            )
            for _ in urls
        ]
        tasks = [
            pools[i % len(urls)].submit(collect, job, urls[i % len(urls)], a.out)
            for i, job in enumerate(jobs)
        ]
        for i, task in enumerate(concurrent.futures.as_completed(tasks), start=1):
            try:
                task.result()
            except Exception as exc:
                errors += 1
                if errors <= 4:
                    print(f"infrastructure error: {exc}", file=sys.stderr)
            if i % 100 == 0 or i == len(jobs):
                print(
                    f"{i}/{len(jobs)} processed, {errors} infrastructure errors",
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
        cmd.add_argument("--grid", choices=["dev", "primary", "mixed"], required=True)
        if name == "run":
            cmd.add_argument("--bundle", required=True, type=Path)
            cmd.add_argument("--out", required=True, type=Path)
            cmd.add_argument("--inflight-per-gpu", type=int, default=4)
            group = cmd.add_mutually_exclusive_group(required=True)
            group.add_argument("--endpoints", help="Comma-separated local /v1 URLs")
            group.add_argument("--endpoints-file", type=Path)
    cal = cmds.add_parser("calibrate")
    cal.add_argument(
        "--completed",
        type=int,
        required=True,
        help="Completed AND officially graded dev episodes",
    )
    cal.add_argument(
        "--gpu-hours",
        type=float,
        required=True,
        help="Allocated cards × elapsed pilot wall hours",
    )
    cal.add_argument("--block", type=int, default=20)
    a = p.parse_args()
    if a.command == "calibrate":
        if a.completed < 0 or a.gpu_hours <= 0 or a.block <= 0:
            p.error("Invalid calibration inputs")
        rate = a.completed / a.gpu_hours
        n = min(160, math.floor(112 * rate * 0.85 / 36))
        print(
            json.dumps(
                dict(episodes_per_gpu_hour=rate, primary_count=n // a.block * a.block)
            )
        )
        return
    jobs = list(cells(json.loads(a.manifest.read_text()), a.grid))
    if a.command == "grid":
        print(
            json.dumps(
                dict(
                    grid=a.grid,
                    episodes=len(jobs),
                    issues=len({r[0]["instance_id"] for r in jobs}),
                    aliases=sorted({f"{a}_s{s}" for _, a, s, _ in jobs}),
                )
            )
        )
    else:
        run(a, jobs)


if __name__ == "__main__":
    main()
