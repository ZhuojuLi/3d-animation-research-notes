#!/usr/bin/env python3
"""Preflight, grade, and audit a complete paired grid with the official SWE-bench-Live grader."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import fcntl
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import numpy as np

from live_backend import NOOP_PATCH, grade_batch
from panel import DESIGN, digest, read_rows
from statistics_paired import evaluate_closed_loop_matrix, exact_rational_sign_flip, holm_adjust


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def checksum(obj):
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def freeze(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if read(path) != data:
            raise ValueError(f"Saved receipt does not match this run: {path}")
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf8", delete=False) as f:
        tmp = Path(f.name)
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    try:
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def score_lock(out):
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".scoring.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def grader_identity(manifest_path, dataset, harness, expected_revision):
    manifest = read(manifest_path)
    dataset_hash = digest(dataset)
    if manifest["dataset_sha256"] != dataset_hash:
        raise ValueError("Private official JSONL differs from the frozen manifest")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(harness), *args], text=True).strip()

    head = git("rev-parse", "HEAD")
    if expected_revision and head != expected_revision:
        raise ValueError(f"Harness HEAD is {head}, expected {expected_revision}")
    if git("status", "--porcelain", "--untracked-files=normal", "--", "evaluation"):
        raise ValueError("Use a clean checkout of the official evaluation directory")
    return {
        "manifest_sha256": digest(manifest_path),
        "dataset_sha256": dataset_hash,
        "harness_commit": head,
        "backend_sha256": digest(Path(__file__).with_name("live_backend.py")),
    }


def check_verdicts(grades, ids):
    if set(grades) != set(ids) or any(type(x) is not bool for x in grades.values()):
        raise ValueError("Incomplete or malformed official grade ledger")


def preflight(args):
    manifest = read(args.manifest)
    identity = grader_identity(args.manifest, args.dataset, args.harness, args.harness_revision)
    instances = list(manifest["dev"])
    if args.panel == "all":
        instances += manifest["primary"]
    images = {r["instance_id"]: r["docker_image"] for r in instances}
    gold = {r["instance_id"]: r["patch"] for r in read_rows(args.dataset) if r["instance_id"] in images}
    if (
        len(images) != len(instances)
        or set(gold) != set(images)
        or not all(p.strip() for p in gold.values())
    ):
        raise ValueError("Incomplete reference patch set or duplicate manifest instance")
    out = args.out / ("preflight-" + args.panel)
    with score_lock(out):
        freeze(
            out / "identity.json", {**identity, "images_sha256": checksum(images), "panel": args.panel}
        )
        for label, patches, expected in (
            ("reference", gold, True),
            ("noop", dict.fromkeys(images, NOOP_PATCH), False),
        ):
            path = out / (label + ".json")
            if path.exists():
                verdicts = read(path)
            else:
                verdicts = grade_batch(
                    args.harness,
                    args.dataset,
                    patches,
                    out / label,
                    args.workers,
                    args.python,
                    images=images,
                )
                check_verdicts(verdicts, images)
                freeze(path, verdicts)
            check_verdicts(verdicts, images)
            bad = [k for k, v in verdicts.items() if v != expected]
            if bad:
                raise ValueError(f"{label} control failed for {len(bad)} instances: {bad}")
        freeze(
            out / "verified.json",
            {
                **identity,
                "instances": sorted(images),
                "reference_resolved": len(images),
                "noop_resolved": 0,
            },
        )
    print(f"Verified {len(images)} reference and {len(images)} substantive no-op controls: {out}")


def load_grid(manifest_path, out):
    from campaign import cells, row_path

    manifest, run = read(manifest_path), read(out / "run.json")
    if run["manifest_sha256"] != digest(manifest_path):
        raise ValueError("run.json and supplied manifest differ")
    groups = defaultdict(list)
    for instance, arm, seed, history in cells(manifest, run["grid"]):
        iid = instance["instance_id"]
        path = row_path(out, iid, arm, seed, history)
        if not path.is_file():
            raise ValueError(f"Incomplete grid: missing {path}")
        raw = path.read_bytes()
        row = json.loads(raw)
        keys = ("instance_id", "repo_family", "arm", "seed", "history_mode")
        if tuple(row[k] for k in keys) != (iid, instance["repo_family"], arm, seed, history):
            raise ValueError(f"Episode identity mismatch in {path}")
        if row.get("infra_error") or row.get("status") in ("infra_error", "infrastructure_error"):
            raise ValueError(f"Infrastructure failure awaiting paired recovery: {path}")
        patch = row["patch"]
        if (
            not isinstance(patch, str)
            or hashlib.sha256(patch.encode()).hexdigest() != row["patch_sha256"]
        ):
            raise ValueError(f"Episode patch hash mismatch in {path}")
        used, calls = row["total_generated_tokens"], row["tool_calls_executed"]
        if (
            type(used) is not int
            or type(calls) is not int
            or not (0 <= used <= 8192 and 0 <= calls <= 8)
        ):
            raise ValueError(f"Episode exceeds design limits or lacks usage in {path}")
        meta = {k: row[k] for k in keys}
        meta.update(
            total_generated_tokens=used,
            tool_calls_executed=calls,
            total_prompt_tokens=row.get("total_prompt_tokens", 0),
            strict_valid_turns=row.get("strict_valid_turns", 0),
            total_turns=row.get("total_turns", 0),
            stop_reason=row.get("stop_reason", ""),
            patch_nonempty=bool(patch.strip()),
        )
        groups[(arm, seed, history)].append(
            (meta, patch, instance["docker_image"], hashlib.sha256(raw).hexdigest())
        )
    if not groups:
        raise ValueError("Cannot grade an empty grid")
    return run, groups


def collect_verdicts(out, groups, args=None):
    rows = []
    for (arm, seed, history), members in sorted(groups.items()):
        folder = out / "grades" / f"{arm}_s{seed}" / history
        stamp = {m["instance_id"]: h for m, _, _, h in members}
        if len(stamp) != len(members):
            raise ValueError("Repeated issue in a grading block")
        path = folder / "ledger.json"
        current = checksum(stamp)
        if path.exists():
            ledger = read(path)
            if ledger["episode_block_sha256"] != current:
                raise ValueError(f"Episode block has changed since official scoring: {path}")
            verdicts = ledger["resolved"]
        elif args is None:
            raise ValueError(f"Missing completed official grading block: {path}")
        else:
            patches = {m["instance_id"]: patch for m, patch, _, _ in members}
            images = {m["instance_id"]: image for m, _, image, _ in members}
            start = time.monotonic()
            verdicts = grade_batch(
                args.harness, args.dataset, patches, folder, args.workers, args.python, images=images
            )
            check_verdicts(verdicts, stamp)
            freeze(
                path,
                {
                    "episode_block_sha256": current,
                    "resolved": verdicts,
                    "official_wall_seconds": round(time.monotonic() - start, 4),
                },
            )
        check_verdicts(verdicts, stamp)
        rows.extend(dict(m, resolved=verdicts[m["instance_id"]]) for m, _, _, _ in members)
    return rows


def history_interactions(rows, contrasts):
    # Retain pairing across issue, fit, arm, and history. Positive values mean the
    # left arm's relative advantage is larger when old assistant thoughts are stripped.
    table = {
        (r["repo_family"], r["instance_id"], r["seed"], r["arm"], r["history_mode"]): int(r["resolved"])
        for r in rows
    }
    families = defaultdict(set)
    for r in rows:
        families[r["repo_family"]].add(r["instance_id"])
    seeds = sorted({r["seed"] for r in rows})
    out = []
    for left, right in contrasts:
        paired = []
        for family, issues in sorted(families.items()):
            per_seed = []
            for seed in seeds:
                diff = sum(
                    table[family, i, seed, left, "strip"]
                    - table[family, i, seed, right, "strip"]
                    - table[family, i, seed, left, "preserve"]
                    + table[family, i, seed, right, "preserve"]
                    for i in issues
                )
                per_seed.append(Fraction(diff, len(issues)))
            paired.append(per_seed)
        arr = 100 * np.asarray(paired, dtype=float)
        rng = np.random.default_rng(42)
        repo_idx = rng.integers(0, len(arr), (20_000, len(arr)))
        seed_idx = rng.integers(0, len(seeds), (20_000, len(seeds)))
        samples = arr[repo_idx[:, :, None], seed_idx[:, None, :]].mean(axis=(1, 2))
        out.append(
            dict(
                left=left,
                right=right,
                seeds=seeds,
                diff_pp=round(float(arr.mean()), 4),
                per_seed_diff_pp=arr.mean(axis=0).round(4).tolist(),
                crossed_repo_seed_ci95_pp=np.quantile(samples, [0.025, 0.975]).round(4).tolist(),
                exploratory_p_exact=exact_rational_sign_flip([sum(v) / len(v) for v in paired]),
            )
        )
    return out


def summarize(rows, grid):
    spec = DESIGN["primary"]
    contrasts = [(spec["arm_ids"][0], arm) for arm in spec["arm_ids"][1:]]
    report = evaluate_closed_loop_matrix(rows, primary_history="both", contrasts=contrasts)
    # Per-history Holm in the general helper is not the registered four-test family.
    primary_tests = []
    for history in spec["test_histories"]:
        for item in report["by_history"][history]["contrasts"]:
            item.pop("p_holm")
            if grid == "primary" and item["right"] in spec["confirmatory_comparators"]:
                primary_tests.append(item)
    if grid == "primary":
        if len(primary_tests) != 4:
            raise ValueError("Incomplete four-test confirmatory family")
        for item, adjusted in zip(primary_tests, holm_adjust([r["p_exact"] for r in primary_tests])):
            item["p_holm_four"] = adjusted
        report["superiority_by_history"] = {
            h: all(r["diff_pp"] > 0 and r["p_holm_four"] < 0.05
                   for r in report["by_history"][h]["contrasts"] if "p_holm_four" in r)
            for h in spec["test_histories"]
        }
    for history, block in report["by_history"].items():
        for arm, values in block["arms"].items():
            arm_rows = [r for r in rows if r["arm"] == arm and r["history_mode"] == history]
            fams = defaultdict(list)
            for r in arm_rows:
                fams[r["repo_family"]].append(r["resolved"])
            values["repo_equal_rate_pct"] = round(
                100 * sum(sum(v) / len(v) for v in fams.values()) / len(fams), 4
            )
            values["mean_prompt_tokens"] = round(
                sum(r["total_prompt_tokens"] for r in arm_rows) / len(arm_rows), 2
            )
            values["stops"] = dict(Counter(r["stop_reason"] for r in arm_rows))
            values["nonempty_patches"] = sum(r["patch_nonempty"] for r in arm_rows)
            turns = sum(r["total_turns"] for r in arm_rows)
            values["strict_protocol_pct"] = (
                round(100 * sum(r["strict_valid_turns"] for r in arm_rows) / turns, 2)
                if turns
                else None
            )
    report["episodes"] = len(rows)
    report["issues"] = len({r["instance_id"] for r in rows})
    report["repository_families"] = len({r["repo_family"] for r in rows})
    report["secondary_strip_minus_preserve_interactions"] = history_interactions(rows, contrasts)
    return report


def score(args):
    out = args.out
    with score_lock(out / "grades"):
        run, groups = load_grid(args.manifest, out)
        receipt = out / "grades" / "identity.json"
        if args.command == "grade":
            identity = grader_identity(args.manifest, args.dataset, args.harness, args.harness_revision)
            if any(run["preflight"].get(k) != v for k, v in identity.items()):
                raise ValueError("Grader identity differs from the verified preflight")
            freeze(receipt, {**identity, "grid": run["grid"], "run_sha256": digest(out / "run.json")})
        identity = read(receipt)
        if (
            identity["run_sha256"] != digest(out / "run.json")
            or identity["grid"] != run["grid"]
            or identity["manifest_sha256"] != digest(args.manifest)
        ):
            raise ValueError("Grading provenance differs from the frozen run")
        rows = collect_verdicts(out, groups, args if args.command == "grade" else None)
        report = summarize(rows, run["grid"])
        freeze(out / "summary.json", {**report, "identity": identity})
        print(f"Verified {len(rows)} graded episodes; summary: {out / 'summary.json'}")


def compare_repeat(manifest, primary, repeat):
    runs = []
    records = []
    for directory, grid in ((primary, "primary"), (repeat, "repeat")):
        run, groups = load_grid(manifest, directory)
        if run["grid"] != grid:
            raise ValueError(f"Expected {grid} run")
        identity = read(directory / "grades/identity.json")
        if identity["run_sha256"] != digest(directory / "run.json"):
            raise ValueError("Run identity mismatch")
        if records and (identity["harness_commit"], identity["dataset_sha256"]) != grader:
            raise ValueError("Repeat must use the same grader and dataset")
        grader = (identity["harness_commit"], identity["dataset_sha256"])
        runs.append(run)
        records.append({(r["arm"], r["seed"], r["history_mode"], r["instance_id"]): r
                        for r in collect_verdicts(directory, groups)})
    if (runs[0]["service"] != runs[1]["service"] or
            runs[0]["source_sha256"] != runs[1]["source_sha256"] or
            any(runs[0]["weights"].get(k) != v for k, v in runs[1]["weights"].items())):
        raise ValueError("Replayed code or adapter weights differ")
    counts = defaultdict(Counter)
    for key, second in records[1].items():
        first = records[0][key]
        block = counts[(key[0], key[1], key[2])]
        block[f"{int(first['resolved'])}_to_{int(second['resolved'])}"] += 1
        block["n"] += 1
    rows = [dict(arm=a, seed=seed, history=h, transitions=dict(c),
                 flips=c["0_to_1"] + c["1_to_0"]) for (a, seed, h), c in sorted(counts.items())]
    freeze(repeat / "rerun_stability.json", {"primary_run_sha256": digest(primary / "run.json"),
                                            "repeat_run_sha256": digest(repeat / "run.json"), "cells": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("preflight", "grade", "audit"):
        p = sub.add_parser(name)
        p.add_argument("--manifest", required=True, type=Path)
        p.add_argument(
            "--out",
            required=True,
            type=Path,
            help="run directory for grade/audit; control directory for preflight",
        )
        if name != "audit":
            p.add_argument(
                "--dataset", type=Path, required=True, help="private official raw full-row JSONL"
            )
            p.add_argument(
                "--harness", type=Path, required=True, help="local official SWE-bench-Live checkout"
            )
            p.add_argument("--harness-revision", choices=[DESIGN["dataset"]["official_harness_commit"]],
                           default=DESIGN["dataset"]["official_harness_commit"])
            p.add_argument("--workers", type=int, default=4)
            p.add_argument(
                "--python", default=sys.executable, help="official evaluation environment interpreter"
            )
        if name == "preflight":
            p.add_argument("--panel", choices=["dev", "all"], default="dev")
    repeat = sub.add_parser("compare-repeat")
    repeat.add_argument("--manifest", type=Path, required=True)
    repeat.add_argument("--primary", type=Path, required=True)
    repeat.add_argument("--repeat", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compare-repeat":
        compare_repeat(args.manifest, args.primary, args.repeat)
        return
    if getattr(args, "workers", 1) < 1:
        parser.error("--workers must be positive")
    if args.command == "preflight":
        preflight(args)
    else:
        score(args)


if __name__ == "__main__":
    main()
