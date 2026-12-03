import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import campaign
import panel


class CampaignTest(unittest.TestCase):
    def test_frozen_panels_are_disjoint_and_hide_scoring_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset, exclusions, sheet, out = (
                root / x for x in ("private", "exclude", "review", "manifest")
            )
            rows = [
                dict(
                    instance_id=f"up__r{i}-3",
                    repo=f"up/r{i}",
                    problem_statement=f"Format value {i}",
                    base_commit="a" * 40,
                    patch=f"hidden gold {i}",
                    test_patch="hidden cases",
                )
                for i in range(3)
            ]
            dataset.write_text("".join(json.dumps(row) + "\n" for row in rows))
            exclusions.write_text('{"repository_families":[]}')
            panel.review_sheet(dataset, sheet)
            with sheet.open(newline="") as f:
                data = list(csv.DictReader(f))
            for i, row in enumerate(data):
                row.update(
                    split="dev" if i == 0 else "test",
                    docker_image="library/toy@sha256:" + "a" * 64,
                )

            def save():
                with sheet.open("w", newline="") as f:
                    w = csv.DictWriter(f, list(data[0]))
                    w.writeheader()
                    w.writerows(data)

            save()
            panel.freeze(dataset, sheet, out, exclusions, 2, 2)
            manifest = json.loads(out.read_text())
            self.assertNotIn("hidden", out.read_text())
            self.assertEqual(
                [
                    len(list(campaign.cells(manifest, grid)))
                    for grid in ("dev", "primary", "repeat")
                ],
                [16, 96, 32],
            )
            data[1]["repo_family"] = data[0]["repo_family"]
            save()
            with self.assertRaises(ValueError):
                panel.freeze(dataset, sheet, root / "bad", exclusions, 2, 2)

    def test_pair_publish_and_resume_together(self):
        from contextlib import nullcontext
        from hashlib import sha256
        from rollout import trace_digest

        issue = dict(instance_id="up__r-3", repo_family="up/r", problem_statement="Correct formatting")
        order = ("strip", "preserve")
        job = (issue, "raw_teacher", 42, order)
        result = dict(patch="PATCH", patch_sha256=sha256(b"PATCH").hexdigest(),
                      turns=[], shared_turn0_sha256=trace_digest(None), logical_repo_path="/testbed",
                      post_turn0_patch_sha256=sha256(b"").hexdigest(), branch_order=list(order))
        records = {h: dict(result, history_mode=h) for h in order}
        with (tempfile.TemporaryDirectory() as tmp,
              patch("live_backend.LiveRepository", return_value=nullcontext(object())),
              patch("rollout.VLLMGenerator"),
              patch("rollout.run_fork_pair", side_effect=[RuntimeError("infra"), records]) as gen):
            out = Path(tmp)
            path = campaign.row_path(out, issue["instance_id"], "raw_teacher", 42, "strip")
            with self.assertRaisesRegex(RuntimeError, "infra"):
                campaign.collect(job, "http://127.0.0.1:8100/v1", out)
            self.assertFalse(path.parent.exists())
            for _ in range(2):
                campaign.collect(job, "http://127.0.0.1:8100/v1", out)
            self.assertEqual(gen.call_count, 2)
            self.assertEqual({f.name for f in path.parent.iterdir()}, {"strip.json", "preserve.json"})
            saved = json.loads(path.read_text())
            saved["patch"] = "altered"
            campaign.atomic_json(path, saved)
            with self.assertRaisesRegex(ValueError, "Invalid forked record"):
                campaign.collect(job, "http://127.0.0.1:8100/v1", out)

    def test_balanced_adjacent_pairs_and_replay_assignment(self):
        rows = [{"instance_id": f"task-{i}"} for i in range(8)]
        manifest = dict(experiment=campaign.DESIGN["id"], primary=rows,
                        design_sha256=campaign.digest(campaign.HERE / "design.json"),
                        repeat_ids=["task-0", "task-3"])
        def orders(grid):
            jobs = list(campaign.cells(manifest, grid))
            pairs = {}
            for i in range(0, len(jobs), 2):
                first, second = jobs[i:i + 2]
                self.assertEqual(first[:3], second[:3])
                self.assertEqual({first[3], second[3]}, {"preserve", "strip"})
                pairs[first[0]["instance_id"], first[1], first[2]] = first[3]
            return pairs
        primary = orders("primary")
        repeat = orders("repeat")
        self.assertEqual(repeat, {k: primary[k] for k in repeat})
        self.assertEqual(list(primary.values()).count("preserve"), len(primary) // 2)
        for seed in campaign.DESIGN["paired_training_seeds"]:
            for arm in campaign.DESIGN["primary"]["arm_ids"]:
                self.assertEqual(sum(h == "strip" for (_, a, s), h in primary.items()
                                     if a == arm and s == seed), len(rows) // 2)


if __name__ == "__main__":
    unittest.main()
