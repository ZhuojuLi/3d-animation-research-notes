"""Inference on complete paired family-by-training-seed grids."""
from __future__ import annotations

import math
from fractions import Fraction

import numpy as np


def sign_flip(differences):
    """Test the absolute paired sum using rational arithmetic for ties."""
    nonzero = [Fraction(x) for x in differences if x]
    n = len(nonzero)
    common = math.lcm(*(v.denominator for v in nonzero))
    integers = [int(v * common) for v in nonzero]
    divisor = math.gcd(*integers) or 1
    weights = [abs(w) // divisor for w in integers]
    observed = abs(sum(integers)) // divisor
    if observed == 0:
        return {"method": "exact_zero_observed", "p_unadjusted": 1.0}
    span = sum(weights)
    if span <= 50_000:
        # Symmetry gives two identical tails. Count only sign assignments in
        # the lower subset-sum tail; all counts use Python (unbounded) integers.
        limit = (span - observed) // 2
        counts = np.zeros(limit + 1, dtype=object)
        counts[0] = 1
        for weight in weights:
            if weight <= limit:
                counts[weight:] += counts[:-weight]
        return {"method": "exact_subset_sum", "p_unadjusted": 2 * sum(counts) / 2**n}
    if n <= 16:
        totals = [0]
        for weight in weights:
            totals = [v + sign * weight for v in totals for sign in (-1, 1)]
        extremes = sum(abs(v) >= observed for v in totals)
        return {"method": "exact_enumeration", "p_unadjusted": extremes / len(totals)}
    draws = 200_000
    rng = np.random.Generator(np.random.PCG64(42))
    dtype = np.int64 if span <= np.iinfo(np.int64).max else object
    vector = np.array(weights, dtype=dtype)
    extremes = 0
    for start in range(0, draws, 1024):
        count = min(1024, draws - start)
        signs = 2 * rng.integers(0, 2, size=(count, n), dtype=np.int8) - 1
        extremes += int(np.count_nonzero(np.abs(signs @ vector) >= observed))
    return {
        "method": "monte_carlo_plus_one", "draws": draws, "seed": 42,
        "extreme_draws": extremes, "p_unadjusted": (extremes + 1) / (draws + 1),
    }


def holm_adjust(p_values):
    order = sorted(range(len(p_values)), key=lambda idx: p_values[idx])
    adjusted = [0.0] * len(order)
    running_max = 0.0
    for rank, idx in enumerate(order):
        running_max = max(running_max, min(1.0, p_values[idx] * (len(order) - rank)))
        adjusted[idx] = running_max
    return adjusted


def paired_contrast(left, right, seeds, *, cost=False, token_ratio=False):
    """Each entry is the exact mean across issues in that family at that seed."""
    diff = left - right
    n_families, n_seeds = diff.shape
    result = sign_flip([sum(row) / n_seeds for row in diff])
    suffix = "tokens" if cost else "pp"
    scale = 1 if cost else 100
    diff = np.asarray(diff, dtype=float) * scale
    result.update(
        n_repo_families=n_families, seeds=seeds,
        **{f"diff_{suffix}": round(float(diff.mean()), 6),
           f"per_seed_diff_{suffix}": diff.mean(axis=0).round(6).tolist()},
    )
    ratio_samples = []
    if token_ratio:
        left = np.asarray(left, dtype=float)
        right = np.asarray(right, dtype=float)
        result["token_ratio"] = round(float(left.mean() / right.mean()), 6) if right.mean() else None
        result["per_seed_token_ratio"] = [
            round(float(a / b), 6) if b else None for a, b in zip(left.mean(axis=0), right.mean(axis=0))
        ]

    # Resample whole families and paired training seeds. Reuse those same
    # indices for both arms, both histories and the numerator/denominator.
    rng = np.random.default_rng(42)
    family_means = diff.mean(axis=1)
    family_samples, crossed_samples = [], []
    for start in range(0, 20_000, 512):
        size = min(512, 20_000 - start)
        f = rng.integers(n_families, size=(size, n_families))
        s = rng.integers(n_seeds, size=(size, n_seeds))
        indices = (f[:, :, None], s[:, None, :])
        family_samples.append(family_means[f].mean(axis=1))
        crossed_samples.append(diff[indices].mean(axis=(1, 2)))
        if token_ratio:
            a = left[indices].mean(axis=(1, 2))
            b = right[indices].mean(axis=(1, 2))
            ratio_samples.append(np.divide(a, b, out=np.full(size, np.nan), where=b != 0))

    def interval(parts):
        values = np.concatenate(parts)
        if not np.all(np.isfinite(values)):
            return None
        return np.quantile(values, [0.025, 0.975]).round(6).tolist()

    result[f"repo_ci95_{suffix}"] = interval(family_samples)
    result[f"crossed_repo_seed_ci95_{suffix}"] = interval(crossed_samples)
    if token_ratio:
        result["crossed_repo_seed_ci95_token_ratio"] = interval(ratio_samples)
    return result
