"""Repo-family paired sign flips, Holm tests and crossed family/fit confidence intervals.

Taken from adaptive-nsp/src/thought_proj/closed_loop_swe.py. Call on a verified complete grid.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np


def exact_rational_sign_flip(diffs: Sequence[Fraction]) -> float:
    """Exact two-sided sign-flip p-value via integer-scaled dynamic programming."""
    nz = [d for d in diffs if d != 0]
    if not nz:
        return 1.0
    scale = math.lcm(*(d.denominator for d in nz))
    weights = [int(d * scale) for d in nz]
    obs = abs(sum(weights))
    counts: Counter[int] = Counter({0: 1})
    for w in weights:
        nxt: Counter[int] = Counter()
        for tot, cnt in counts.items():
            nxt[tot + w] += cnt
            nxt[tot - w] += cnt
        counts = nxt
    tail = sum(cnt for tot, cnt in counts.items() if abs(tot) >= obs)
    return float(tail / (2 ** len(weights)))


def holm_adjust(p_values: Sequence[float]) -> List[float]:
    """Holm-Bonferroni step-down familywise adjusted p-values."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, p_values[idx] * (m - rank))
        running_max = max(running_max, val)
        adjusted[idx] = running_max
    return adjusted


def evaluate_closed_loop_matrix(
    records: Sequence[Dict[str, Any]],
    *,
    primary_history: str = "strip",
    contrasts: Sequence[Tuple[str, str]] = (
        ("weighted_nsp_edits", "short_edits"),
        ("weighted_nsp_edits", "raw_edits"),
    ),
    n_bootstrap: int = 20000,
    rng_seed: int = 42,
) -> Dict[str, Any]:
    """Aggregate paired closed-loop episodes by repository family with Holm & crossed bootstrap."""
    by_hist: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        by_hist[str(r["history_mode"])].append(r)

    report: Dict[str, Any] = {"primary_history": primary_history, "by_history": {}}
    for hmode, rows in sorted(by_hist.items()):
        # Organize: arm -> repo_family -> issue -> seed -> resolved (0/1)
        grid: Dict[str, Dict[str, Dict[str, Dict[int, int]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(dict))
        )
        costs: Dict[str, Counter[str]] = defaultdict(Counter)
        for r in rows:
            arm = str(r["arm"])
            fam = str(r["repo_family"])
            iid = str(r["instance_id"])
            seed = int(r["seed"])
            grid[arm][fam][iid][seed] = int(bool(r["resolved"]))
            costs[arm]["episodes"] += 1
            costs[arm]["resolved"] += int(bool(r["resolved"]))
            costs[arm]["generated_tokens"] += int(r.get("total_generated_tokens", 0))
            costs[arm]["tool_calls"] += int(r.get("tool_calls_executed", 0))
            costs[arm]["infra_errors"] += int(bool(r.get("infra_error")))

        arm_summary: Dict[str, Any] = {}
        for arm, c in sorted(costs.items()):
            eps = max(1, c["episodes"])
            arm_summary[arm] = {
                "episodes": c["episodes"],
                "resolved": c["resolved"],
                "issue_equal_rate_pct": round(100.0 * c["resolved"] / eps, 2),
                "mean_generated_tokens": round(c["generated_tokens"] / eps, 1),
                "mean_tool_calls": round(c["tool_calls"] / eps, 2),
                "infra_errors": c["infra_errors"],
            }

        contrast_results: List[Dict[str, Any]] = []
        raw_ps: List[float] = []
        for left, right in contrasts:
            if left not in grid or right not in grid:
                continue
            fams = sorted(set(grid[left].keys()) & set(grid[right].keys()))
            if not fams:
                continue
            # Determine common seeds across all paired issues
            common_seeds: Optional[Set[int]] = None
            for fam in fams:
                issues = sorted(set(grid[left][fam].keys()) & set(grid[right][fam].keys()))
                for iid in issues:
                    s_both = set(grid[left][fam][iid].keys()) & set(grid[right][fam][iid].keys())
                    common_seeds = s_both if common_seeds is None else (common_seeds & s_both)
            seeds = sorted(common_seeds or set())
            if not seeds:
                continue

            # Build matrix M[fam_idx, seed_idx] = exact Fraction diff in resolved rate for that repo family & seed
            mat_frac: List[List[Fraction]] = []
            fam_mean_diffs: List[Fraction] = []
            for fam in fams:
                issues = sorted(set(grid[left][fam].keys()) & set(grid[right][fam].keys()))
                row_fracs: List[Fraction] = []
                for s in seeds:
                    diff_sum = sum(grid[left][fam][iid][s] - grid[right][fam][iid][s] for iid in issues)
                    row_fracs.append(Fraction(diff_sum, len(issues)))
                mat_frac.append(row_fracs)
                fam_mean_diffs.append(sum(row_fracs, Fraction(0)) / len(seeds))

            p_exact = exact_rational_sign_flip(fam_mean_diffs)
            raw_ps.append(p_exact)

            mat_np = np.array([[float(x) * 100.0 for x in row] for row in mat_frac], dtype=float)
            rng = np.random.default_rng(rng_seed)
            n_f, n_s = mat_np.shape
            f_idx = rng.integers(0, n_f, size=(n_bootstrap, n_f))
            s_idx = rng.integers(0, n_s, size=(n_bootstrap, n_s))
            # Joint bootstrap over repository families and paired seeds
            boot_means = mat_np[f_idx[:, :, None], s_idx[:, None, :]].mean(axis=(1, 2))
            ci_crossed = np.quantile(boot_means, [0.025, 0.975]).round(4).tolist()
            fam_means_np = mat_np.mean(axis=1)
            f_boot = rng.choice(fam_means_np, size=(n_bootstrap, n_f), replace=True).mean(axis=1)
            ci_repo = np.quantile(f_boot, [0.025, 0.975]).round(4).tolist()

            contrast_results.append(
                {
                    "left": left,
                    "right": right,
                    "n_repo_families": n_f,
                    "n_seeds": n_s,
                    "seeds": seeds,
                    "diff_pp": round(float(mat_np.mean()), 4),
                    "per_seed_diff_pp": [round(float(x), 4) for x in mat_np.mean(axis=0)],
                    "repo_ci95_pp": ci_repo,
                    "crossed_repo_seed_ci95_pp": ci_crossed,
                    "p_exact": p_exact,
                }
            )

        if raw_ps:
            adj = holm_adjust(raw_ps)
            for item, p_h in zip(contrast_results, adj):
                item["p_holm"] = p_h

        report["by_history"][hmode] = {
            "arms": arm_summary,
            "contrasts": contrast_results,
        }
    return report
