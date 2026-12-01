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
            panel.freeze(dataset, sheet, out, exclusions, 2, 1, 2)
            manifest = json.loads(out.read_text())
            self.assertNotIn("hidden", out.read_text())
            self.assertEqual(
                [
                    len(list(campaign.cells(manifest, grid)))
                    for grid in ("dev", "primary", "mixed")
                ],
                [18, 72, 24],
            )
            data[1]["repo_family"] = data[0]["repo_family"]
            save()
            with self.assertRaises(ValueError):
                panel.freeze(dataset, sheet, root / "bad", exclusions, 2, 1, 2)

    def test_completed_cell_resumes_without_any_regeneration(self):
        from contextlib import nullcontext
        from hashlib import sha256

        job = (
            dict(
                instance_id="up__r-3",
                repo_family="up/r",
                problem_statement="Correct formatting",
            ),
            "raw_edits",
            42,
            "strip",
        )
        box = nullcontext(object())
        result = dict(patch="PATCH\n", patch_sha256=sha256(b"PATCH\n").hexdigest())
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("live_backend.LiveRepository", return_value=box),
            patch("rollout.VLLMGenerator"),
            patch("rollout.run_episode", return_value=result) as gen,
        ):
            campaign.collect(job, "http://127.0.0.1:8100/v1", Path(tmp))
            campaign.collect(job, "http://127.0.0.1:8100/v1", Path(tmp))
            self.assertEqual(gen.call_count, 1)
            path = campaign.row_path(Path(tmp), "up__r-3", "raw_edits", 42, "strip")
            saved = json.loads(path.read_text())
            saved["patch"] = "altered"
            campaign.atomic_json(path, saved)
            with self.assertRaises(ValueError):
                campaign.collect(job, "http://127.0.0.1:8100/v1", Path(tmp))


if __name__ == "__main__":
    unittest.main()
