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
from statistics_paired import holm_adjust, paired_contrast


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


def episode_metrics(row, path):
    """Derive endpoints and interface diagnostics from the archived trace."""
    turns = row["turns"]
    if len(turns) != row["total_turns"] or any(t["turn_index"] != i for i, t in enumerate(turns)):
        raise ValueError(f"Inconsistent turn sequence in {path}")
    if sum(t["generated_tokens"] for t in turns) != row["total_generated_tokens"]:
        raise ValueError(f"Inconsistent token accounting in {path}")
    if sum("tool_call" in t for t in turns) != row["tool_calls_executed"]:
        raise ValueError(f"Inconsistent tool call count in {path}")
    first = turns[0] if turns else {}
    if row["shared_turn0_sha256"] != checksum(first if turns else None):
        raise ValueError(f"Invalid shared Turn-0 hash in {path}")
    if sorted(row["branch_order"]) != ["preserve", "strip"] or not row["logical_repo_path"]:
        raise ValueError(f"Invalid fork metadata in {path}")
    state_hash = row["post_turn0_patch_sha256"]
    if len(state_hash) != 64 or any(c not in "0123456789abcdef" for c in state_hash):
        raise ValueError(f"Invalid shared Turn-0 state hash in {path}")
    edited = False
    valid_views = []
    for t in turns:
        if "tool_call" in t:
            if t["tool_status"] not in {"accepted", "rejected"}:
                raise ValueError(f"Invalid tool response status in {path}")
            if t["operation_kind"] == "edit":
                if type(t["edit_changed"]) is not bool:
                    raise ValueError(f"Missing edit verification in {path}")
                edited |= t["edit_changed"] and t["tool_status"] == "accepted"
        action = t.get("tool_call", {})
        inspected = t.get("operation_kind") == "inspect" and t.get("tool_status") == "accepted"
        if action.get("name") == "str_replace_editor":
            view = action["arguments"].get("command") == "view"
        else:
            words = action.get("arguments", {}).get("command", "").split()
            view = bool(words and words[0] in {"ls", "find", "cat", "rg", "grep"})
        valid_views.append(inspected and view)

    last = turns[-1] if turns else {}
    submitted = last.get("tool_status") == "accepted" and last.get("tool_call", {}).get("name") == "submit"
    if submitted != (row["stop_reason"] == "submitted"):
        raise ValueError(f"Explicit submit inconsistent with final action in {path}")
    first_call = first.get("tool_call", {})
    inspected = first.get("operation_kind") == "inspect" and first.get("tool_status") == "accepted"
    return dict(
        explicitly_submitted=submitted, actual_edit=edited, any_valid_view=any(valid_views),
        first_tool=first_call.get("name", "none"), first_operation=first.get("operation_kind", "none"),
        first_tool_status=first.get("tool_status", "no_call" if first else "no_generation"),
        first_parse=first.get("parse_note", "no_generation"), first_valid_view=bool(valid_views and valid_views[0]),
        first_accepted_inspection=inspected,
    )


def load_grid(manifest_path, out):
    from campaign import cells, row_path

    manifest, run = read(manifest_path), read(out / "run.json")
    if run["manifest_sha256"] != digest(manifest_path):
        raise ValueError("run.json and supplied manifest differ")
    groups = defaultdict(list)
    fork_pairs = {}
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
        metrics = episode_metrics(row, path)
        pair_key = (iid, arm, seed)
        fork_fields = (row["shared_turn0_sha256"], row["post_turn0_patch_sha256"],
                       row["logical_repo_path"], tuple(row["branch_order"]))
        if pair_key in fork_pairs and fork_pairs[pair_key] != fork_fields:
            raise ValueError(f"Histories do not share Turn 0 and filesystem identity: {pair_key}")
        fork_pairs[pair_key] = fork_fields
        meta = {k: row[k] for k in keys}
        meta.update(
            total_generated_tokens=used,
            tool_calls_executed=calls,
            total_prompt_tokens=row.get("total_prompt_tokens", 0),
            strict_valid_turns=row.get("strict_valid_turns", 0),
            total_turns=row.get("total_turns", 0),
            stop_reason=row.get("stop_reason", ""),
            patch_nonempty=bool(patch.strip()),
            **metrics,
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
        for meta, _, _, _ in members:
            passed = verdicts[meta["instance_id"]]
            rows.append(dict(meta, resolved=passed, successful_submit=passed and meta["explicitly_submitted"]))
    return rows


METRICS = {
    "working_tree": "resolved",
    "successful_submit": "successful_submit",
    "generated_tokens": "total_generated_tokens",
}


def family_matrices(rows, spec):
    """One complete family x seed matrix per history, arm, and endpoint."""
    seeds = sorted({r["seed"] for r in rows})
    families = defaultdict(set)
    records = {}
    for r in rows:
        family, iid, seed, arm, hist = (r[k] for k in ("repo_family", "instance_id", "seed", "arm", "history_mode"))
        key = (family, iid, seed, arm, hist)
        if key in records:
            raise ValueError(f"Duplicate scoring cell {key}")
        records[key] = r
        families[family].add(iid)
    matrices = {}
    for h in spec["test_histories"]:
        for arm in spec["arm_ids"]:
            for metric, field in METRICS.items():
                values = []
                for family, issues in sorted(families.items()):
                    values.append([
                        Fraction(sum(int(records[family, iid, seed, arm, h][field]) for iid in issues), len(issues))
                        for seed in seeds
                    ])
                matrices[h, arm, metric] = np.asarray(values, dtype=object)
    return seeds, matrices


def arm_summary(rows, seeds, mats, h, arm):
    stops = Counter(r["stop_reason"] for r in rows)
    n = len(rows)
    by_seed = {}
    wt = np.asarray(mats[h, arm, "working_tree"], dtype=float)
    sub = np.asarray(mats[h, arm, "successful_submit"], dtype=float)
    cost = np.asarray(mats[h, arm, "generated_tokens"], dtype=float)
    for j, seed in enumerate(seeds):
        group = [r for r in rows if r["seed"] == seed]
        by_seed[str(seed)] = dict(
            episodes=len(group), resolved=sum(r["resolved"] for r in group),
            successful_submit=sum(r["successful_submit"] for r in group),
            repo_equal_working_tree_pct=round(100 * float(wt[:, j].mean()), 4),
            repo_equal_successful_submit_pct=round(100 * float(sub[:, j].mean()), 4),
            repo_equal_mean_generated_tokens=round(float(cost[:, j].mean()), 4),
        )
    passed = sum(r["resolved"] for r in rows)
    delivered = sum(r["successful_submit"] for r in rows)
    edited = sum(r["actual_edit"] for r in rows)
    turns = sum(r["total_turns"] for r in rows)
    return dict(
        episodes=n, resolved=passed, successful_submit=delivered,
        explicitly_submitted=sum(r["explicitly_submitted"] for r in rows),
        solved_without_submit=passed-delivered,
        issue_equal_rate_pct=round(100 * passed / n, 2), repo_equal_rate_pct=round(100 * float(wt.mean()), 4),
        issue_equal_successful_submit_pct=round(100 * delivered / n, 2),
        repo_equal_successful_submit_pct=round(100 * float(sub.mean()), 4),
        mean_generated_tokens=round(sum(r["total_generated_tokens"] for r in rows) / n, 4),
        repo_equal_mean_generated_tokens=round(float(cost.mean()), 4),
        mean_prompt_tokens=round(sum(r["total_prompt_tokens"] for r in rows) / n, 2),
        mean_tool_calls=round(sum(r["tool_calls_executed"] for r in rows) / n, 2),
        strict_protocol_pct=round(100 * sum(r["strict_valid_turns"] for r in rows) / turns, 2) if turns else None,
        nonempty_patches=sum(r["patch_nonempty"] for r in rows), stops=dict(stops),
        solved_without_submit_stops=dict(Counter(r["stop_reason"] for r in rows if r["resolved"] and not r["explicitly_submitted"])),
        episodes_with_valid_view=sum(r["any_valid_view"] for r in rows),
        valid_view_rate_pct=round(100 * sum(r["any_valid_view"] for r in rows) / n, 4),
        episodes_with_changed_edit=edited, changed_edit_rate_pct=round(100 * edited / n, 4), by_seed=by_seed,
    )


def development_interface(rows):
    result = {}
    for arm in sorted({r["arm"] for r in rows}):
        # Shared starts are observed once per task/seed/arm. Keep branch-level
        # edit diagnostics by history in by_history rather than doubling starts.
        starts = [r for r in rows if r["arm"] == arm and r["history_mode"] == "preserve"]
        n = len(starts)
        status = Counter(r["first_tool_status"] for r in starts)
        views = sum(r["first_valid_view"] for r in starts)
        result[arm] = dict(
            shared_starts=n, first_tool_status=dict(status),
            first_tools=dict(Counter(r["first_tool"] for r in starts)),
            first_operations=dict(Counter(r["first_operation"] for r in starts)),
            first_parse_notes=dict(Counter(r["first_parse"] for r in starts)),
            rejected_first_tool_calls=status["rejected"], first_tool_rejection_pct_of_starts=round(100 * status["rejected"] / n, 4),
            valid_first_views=views, valid_first_view_pct_of_starts=round(100 * views / n, 4),
            accepted_first_inspections=sum(r["first_accepted_inspection"] for r in starts),
        )
    return result


def summarize(rows, grid):
    spec = DESIGN["primary"]
    seeds, mats = family_matrices(rows, spec)
    v2 = spec["arm_ids"][0]
    report = {
        "episodes": len(rows), "issues": len({r["instance_id"] for r in rows}),
        "repository_families": len({r["repo_family"] for r in rows}),
        "by_history": {}, "secondary_preserve_minus_strip_interactions": [],
    }
    tests = {}
    for h in spec["test_histories"]:
        block = {"arms": {}, "contrasts": []}
        for arm in spec["arm_ids"]:
            group = [r for r in rows if r["arm"] == arm and r["history_mode"] == h]
            block["arms"][arm] = arm_summary(group, seeds, mats, h, arm)
            if arm == v2:
                continue
            for metric in METRICS:
                cost = metric == "generated_tokens"
                estimate = paired_contrast(mats[h, v2, metric], mats[h, arm, metric], seeds, cost=cost, token_ratio=cost)
                item = dict(history=h, left=v2, right=arm, metric=metric, **estimate)
                block["contrasts"].append(item)
                tests[h, v2, arm, metric] = item
        report["by_history"][h] = block

    for arm in spec["arm_ids"][1:]:
        for metric in METRICS:
            left = mats["preserve", v2, metric] - mats["preserve", arm, metric]
            right = mats["strip", v2, metric] - mats["strip", arm, metric]
            estimate = paired_contrast(left, right, seeds, cost=metric == "generated_tokens")
            report["secondary_preserve_minus_strip_interactions"].append(
                dict(left=v2, right=arm, metric=metric, **estimate)
            )

    if grid == "primary":
        primary = []
        for test in spec["confirmatory_tests"]:
            item = tests[test["history"], test["left"], test["right"], test["metric"]]
            primary.append(dict(id=test["id"], direction=test["direction"], **item))
        if len(primary) != 2 or len({t["id"] for t in primary}) != 2:
            raise ValueError("Confirmatory family must contain the two preregistered comparisons")
        for item, adjusted in zip(primary, holm_adjust([c["p_unadjusted"] for c in primary])):
            item["p_holm_two"] = adjusted
            diff = item["diff_tokens"] if item["metric"] == "generated_tokens" else item["diff_pp"]
            item["supports_direction"] = adjusted < 0.05 and (diff < 0 if item["direction"] == "lower" else diff > 0)
        report["confirmatory_tests"] = primary
    if grid == "dev":
        report["development_interface"] = development_interface(rows)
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
    grader = None
    for directory, grid in ((primary, "primary"), (repeat, "repeat")):
        run, groups = load_grid(manifest, directory)
        if run["grid"] != grid:
            raise ValueError(f"Expected {grid} run")
        identity = read(directory / "grades/identity.json")
        if identity["run_sha256"] != digest(directory / "run.json"):
            raise ValueError("Run identity mismatch")
        if grader is not None and (identity["harness_commit"], identity["dataset_sha256"]) != grader:
            raise ValueError("Repeat must use the same grader and dataset")
        grader = (identity["harness_commit"], identity["dataset_sha256"])
        runs.append(run)
        records.append({(r["arm"], r["seed"], r["history_mode"], r["instance_id"]): r
                        for r in collect_verdicts(directory, groups)})
    if (runs[0]["service"] != runs[1]["service"] or
            runs[0]["source_sha256"] != runs[1]["source_sha256"] or
            any(runs[0]["weights"].get(k) != v for k, v in runs[1]["weights"].items())):
        raise ValueError("Replayed code or adapter weights differ")
    stability = defaultdict(list)
    for key, second in records[1].items():
        first = records[0][key]
        stability[key[:3]].append((first, second))
    rows = []
    for (arm, seed, hist), observations in sorted(stability.items()):
        outcomes = {}
        for metric in ("resolved", "successful_submit"):
            transitions = Counter(f"{int(a[metric])}_to_{int(b[metric])}" for a, b in observations)
            outcomes[metric] = dict(transitions=dict(transitions), flips=transitions["0_to_1"] + transitions["1_to_0"])
        token_changes = [b["total_generated_tokens"] - a["total_generated_tokens"] for a, b in observations]
        rows.append(dict(
            arm=arm, seed=seed, history=hist, episodes=len(observations),
            transitions={**outcomes["resolved"]["transitions"], "n": len(observations)}, flips=outcomes["resolved"]["flips"],
            successful_submit=outcomes["successful_submit"], mean_token_change=round(float(np.mean(token_changes)), 4),
            mean_absolute_token_change=round(float(np.mean(np.abs(token_changes))), 4),
        ))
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
