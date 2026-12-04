"""Export the Round 02 rewrite mask and lengths without exposing v2 text to the generator."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tarfile

from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[2]


def build(tokenizer_path):
    assets = json.loads((ROOT / "runner/training/assets.json").read_text())
    if hashlib.sha256(tokenizer_path.read_bytes()).hexdigest() != assets["base_sha256"]["tokenizer.json"]:
        raise ValueError("Use the frozen Qwen3-8B tokenizer.json")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    arms = ("raw_teacher", "redist_projection", "v2_projection")
    corpora = []
    with tarfile.open(ROOT / "h100-round3-corpora.tar.gz") as archive:
        for arm in arms:
            source = archive.extractfile("corpora/" + arm + ".jsonl").read()
            if hashlib.sha256(source).hexdigest() != assets["corpora"][arm]["sha256"]:
                raise ValueError(f"Training corpus digest mismatch: {arm}")
            corpora.append([json.loads(line) for line in source.splitlines()])
    targets = []
    counts = Counter()
    for rows in zip(*corpora, strict=True):
        if len({r["id"] for r in rows}) != 1:
            raise ValueError("Trajectory order differs")
        for idx, msgs in enumerate(zip(*(r["messages"] for r in rows), strict=True)):
            fixed = [{k:v for k,v in m.items() if k != "reasoning_content"} for m in msgs]
            if fixed[1:] != fixed[:1]*2:
                raise ValueError(f"Message content or action differs at {rows[0]['id']} / {idx}")
            if msgs[0]["role"] != "assistant":
                continue
            raw, redist, v2 = (m.get("reasoning_content") or "" for m in msgs)
            counts["assistant_messages"] += 1
            counts["v2_rewrites"] += raw != v2
            counts["redist_rewrites"] += raw != redist
            counts["both_rewrite"] += raw != v2 and raw != redist
            if raw != v2:
                targets.append(dict(trajectory_id=rows[0]["id"], message_index=idx,
                                    target_tokens=len(tokenizer.encode(v2, add_special_tokens=False).ids)))
    return dict(counts=dict(counts), targets=targets)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tokenizer_json", type=Path)
    print(json.dumps(build(p.parse_args().tokenizer_json), indent=2))
