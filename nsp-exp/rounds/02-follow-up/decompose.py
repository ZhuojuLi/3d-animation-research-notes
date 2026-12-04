"""Reconcile Round 01 v2 minus ReDiST token differences using private episode files."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "results/h100-r3-20261204"
ARMS = ("v2_projection", "redist_projection")


def turn_counts(path, identity):
    row = json.loads(path.read_text())
    fields = ("instance_id", "repo_family", "arm", "seed", "history_mode")
    if tuple(row[k] for k in fields) != identity:
        raise ValueError(f"Episode identity mismatch in {path}")
    counts = []
    for index, turn in enumerate(row["turns"]):
        n = turn["generated_tokens"]
        if turn["turn_index"] != index or type(n) is not int or n < 0:
            raise ValueError(f"Invalid turn {index} in {path}")
        counts.append(n)
    if sum(counts) != row["total_generated_tokens"] or len(counts) != row["total_turns"]:
        raise ValueError(f"Episode token total differs in {path}")
    return counts, row["stop_reason"]


def components(left, right):
    a, stop_a = left
    b, stop_b = right
    common = min(len(a), len(b))
    parts = Counter({"first_shared_index": a[0]-b[0] if common else 0,
                     "later_shared_indices": sum(a[1:common])-sum(b[1:common]),
                     "tail": sum(a[common:])-sum(b[common:])})
    if len(a) != len(b):
        reason = "v2:" + stop_a if len(a) < len(b) else "redist:" + stop_b
        parts["tail_after_" + reason] = parts["tail"]
    assert parts["first_shared_index"] + parts["later_shared_indices"] + parts["tail"] == sum(a)-sum(b)
    return parts


def summarize(episodes):
    panel = json.loads((ARCHIVE / "test-panel-index.json").read_text())["primary"]
    seeds = json.loads((ROOT / "runner/design.json").read_text())["paired_training_seeds"]
    old = json.loads((ARCHIVE / "primary-run/summary.json").read_text())["by_history"]
    result = {}
    for history in ("preserve", "strip"):
        seed_values = {}
        for seed in seeds:
            family_totals = defaultdict(Counter)
            family_n = Counter()
            for row in panel:
                iid, fam = row["instance_id"], row["repo_family"]
                key = hashlib.sha256(iid.encode()).hexdigest()
                pair = [turn_counts(episodes / f"{arm}_s{seed}" / key / (history + ".json"),
                                    (iid, fam, arm, seed, history)) for arm in ARMS]
                family_totals[fam].update(components(*pair))
                family_n[fam] += 1
            means = Counter()
            for fam, sums in family_totals.items():
                for k, v in sums.items():
                    means[k] += Fraction(v, family_n[fam] * len(family_n))
            seed_values[seed] = means
        keys = sorted(set().union(*seed_values.values()))
        pooled = {k: sum(v[k] for v in seed_values.values())/len(seeds) for k in keys}
        diff = sum(pooled[k] for k in ("first_shared_index", "later_shared_indices", "tail"))
        arms = old[history]["arms"]
        reference = (arms[ARMS[0]]["repo_equal_mean_generated_tokens"] -
                     arms[ARMS[1]]["repo_equal_mean_generated_tokens"])
        if abs(float(diff)-reference) > 0.00011:
            raise ValueError(f"Original {history} totals do not reconcile")
        result[history] = dict(pairs=len(panel)*len(seeds), families=len(family_n),
                               total_delta=float(diff), components={k:float(v) for k,v in pooled.items()},
                               by_seed={s:{k:float(v[k]) for k in keys} for s,v in seed_values.items()})
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes", type=Path, help="Round 01 primary-run/episodes directory")
    print(json.dumps(summarize(p.parse_args().episodes), indent=2))
