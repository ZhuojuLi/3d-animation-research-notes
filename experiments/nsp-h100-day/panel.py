"""Prepare a frozen, repository-disjoint public manifest and private official dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_new(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as f:
        f.write(text)


def read_rows(path):
    with path.open(encoding="utf8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def balanced(rows, n):
    def rank(value):
        return hashlib.sha256(("20261201:" + value).encode()).digest()

    groups = defaultdict(list)
    for row in sorted(rows, key=lambda r: rank(r["instance_id"])):
        groups[row["repo_family"]].append(row)
    ordered = sorted(groups, key=rank)
    result = []
    for i in range(max(map(len, groups.values()), default=0)):
        result.extend(groups[f][i] for f in ordered if i < len(groups[f]))
        if len(result) >= n:
            return result[:n]
    raise ValueError(f"Only {len(result)} eligible issues for {n} requested")


def review_sheet(dataset, output):
    fields = [
        "instance_id",
        "repo_family",
        "split",
        "docker_image",
        "problem_statement",
    ]
    with output.open("x", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for r in read_rows(dataset):
            w.writerow(
                dict(
                    instance_id=r["instance_id"],
                    repo_family=r["repo"].lower(),
                    split="",
                    docker_image=r.get("docker_image", ""),
                    problem_statement=r["problem_statement"],
                )
            )


def pin_images(sheet, output):
    from live_backend import default_image

    with sheet.open(encoding="utf8", newline="") as src:
        reader = csv.DictReader(src)
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        if row["split"].strip() not in ("dev", "test"):
            continue
        ref = row["docker_image"].strip() or default_image(row["instance_id"])
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/@-]*", ref):
            raise ValueError(f"Invalid image reference for {row['instance_id']}")
        subprocess.run(["docker", "pull", ref], check=True)
        digests = json.loads(
            subprocess.check_output(
                [
                    "docker",
                    "image",
                    "inspect",
                    "--format",
                    "{{json .RepoDigests}}",
                    ref,
                ],
                text=True,
            )
        )
        name = ref.split("@")[0]
        # A tag is after the final slash, while a registry port is before it.
        if ":" in name.rsplit("/", 1)[-1]:
            name = name.rsplit(":", 1)[0]
        matches = [
            item
            for item in digests
            if item.split("@")[0].removeprefix("docker.io/")
            == name.removeprefix("docker.io/")
        ]
        if "@" in ref:
            matches = [
                item for item in matches if item.split("@")[1] == ref.split("@")[1]
            ]
        if len(matches) != 1:
            raise ValueError(f"Cannot uniquely pin {ref}; inspect its RepoDigests")
        row["docker_image"] = matches[0]
    with output.open("x", encoding="utf8", newline="") as dst:
        writer = csv.DictWriter(dst, fields)
        writer.writeheader()
        writer.writerows(rows)


def freeze(
    dataset,
    sheet,
    output,
    exclusions,
    primary_count,
    control_count,
    min_families,
    dev_only=False,
):
    if not dev_only and (
        not 0 < min_families <= primary_count or not 0 < control_count <= primary_count
    ):
        raise ValueError("Invalid primary, control or minimum family counts")
    official = {}
    for r in read_rows(dataset):
        if r["instance_id"] in official:
            raise ValueError(f"Duplicate dataset instance {r['instance_id']}")
        official[r["instance_id"]] = r
    blocked = set(json.loads(exclusions.read_text())["repository_families"])
    pools = {"dev": [], "test": []}
    seen_ids, seen_text, seen_patches = set(), set(), set()
    with sheet.open(encoding="utf8", newline="") as f:
        for entry in csv.DictReader(f):
            split = entry["split"].strip()
            if not split or split == "exclude":
                continue
            iid = entry["instance_id"]
            r = official[iid]
            family = entry["repo_family"].strip().lower()
            repo = r["repo"].lower()
            image = entry["docker_image"].strip()
            if split not in pools or family in blocked or repo in blocked:
                raise ValueError(f"Invalid split or excluded repository: {iid}")
            if not re.fullmatch(r"[a-z0-9_.-]+/[a-z0-9_.-]+", family):
                raise ValueError(f"Invalid repository family: {iid}")
            if not re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", image):
                raise ValueError(f"Pin a registry image digest for {iid}")
            if not re.fullmatch(r"[0-9a-fA-F]{40}", r["base_commit"]):
                raise ValueError(f"Missing full base revision for {iid}")
            text_key = " ".join(r["problem_statement"].lower().split())
            patch_key = (r.get("patch") or "").strip()
            if (
                not text_key
                or not patch_key
                or iid in seen_ids
                or text_key in seen_text
                or patch_key in seen_patches
            ):
                raise ValueError(
                    f"Missing or duplicated retained issue/statement/gold patch: {iid}"
                )
            seen_ids.add(iid)
            seen_text.add(text_key)
            seen_patches.add(patch_key)
            pools[split].append(
                dict(
                    instance_id=iid,
                    repo_family=family,
                    repo=repo,
                    base_commit=r["base_commit"],
                    docker_image=image,
                    problem_statement=r["problem_statement"],
                )
            )
    dev_families = {r["repo_family"] for r in pools["dev"]}
    test_families = {r["repo_family"] for r in pools["test"]}
    if (
        not dev_families
        or dev_families & test_families
        or (not dev_only and len(test_families) < min_families)
    ):
        raise ValueError(
            "Need a separate development panel and sufficient unseen test families"
        )
    test = [] if dev_only else balanced(pools["test"], primary_count)
    result = dict(
        version=1,
        dataset_sha256=digest(dataset),
        exclusions_sha256=digest(exclusions),
        review_sha256=digest(sheet),
        dev=balanced(pools["dev"], len(pools["dev"])),
        primary=test,
        mixed_ids=[]
        if dev_only
        else [r["instance_id"] for r in balanced(test, control_count)],
    )
    write_new(output, json.dumps(result, ensure_ascii=False, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("--revision", required=True, help="40-hex HF dataset commit")
    fetch.add_argument("--split", required=True)
    fetch.add_argument("--config")
    fetch.add_argument("--out", type=Path, required=True)
    sheet = sub.add_parser("review-sheet")
    sheet.add_argument("--dataset", type=Path, required=True)
    sheet.add_argument("--out", type=Path, required=True)
    pin = sub.add_parser("pin-images")
    pin.add_argument("--sheet", type=Path, required=True)
    pin.add_argument("--out", type=Path, required=True)
    fr = sub.add_parser("freeze")
    fr.add_argument("--dataset", type=Path, required=True)
    fr.add_argument("--sheet", type=Path, required=True)
    fr.add_argument("--out", type=Path, required=True)
    fr.add_argument(
        "--exclusions", type=Path, default=Path(__file__).with_name("exclusions.json")
    )
    fr.add_argument("--primary-count", type=int, default=160)
    fr.add_argument("--control-count", type=int, default=40)
    fr.add_argument("--min-families", type=int, default=20)
    fr.add_argument("--dev-only", action="store_true")
    a = p.parse_args()
    if a.command == "fetch":
        from datasets import load_dataset

        if not re.fullmatch(r"[a-fA-F0-9]{40}", a.revision):
            p.error("Pass a full dataset commit")
        ds = load_dataset(
            "SWE-bench-Live/SWE-bench-Live",
            name=a.config,
            revision=a.revision,
            split=a.split,
        )
        write_new(
            a.out,
            "".join(
                json.dumps(dict(r), ensure_ascii=False, default=str) + "\n" for r in ds
            ),
        )
        write_new(
            a.out.with_suffix(a.out.suffix + ".source.json"),
            json.dumps(
                dict(
                    repository="SWE-bench-Live/SWE-bench-Live",
                    revision=a.revision,
                    config=a.config,
                    split=a.split,
                    sha256=digest(a.out),
                ),
                indent=2,
            )
            + "\n",
        )
    elif a.command == "review-sheet":
        review_sheet(a.dataset, a.out)
    elif a.command == "pin-images":
        pin_images(a.sheet, a.out)
    else:
        freeze(
            a.dataset,
            a.sheet,
            a.out,
            a.exclusions,
            a.primary_count,
            a.control_count,
            a.min_families,
            a.dev_only,
        )


if __name__ == "__main__":
    main()
