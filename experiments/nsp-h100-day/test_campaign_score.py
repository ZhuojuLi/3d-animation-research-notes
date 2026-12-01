import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from campaign import atomic_json, cells, row_path
from campaign_score import history_interactions, load_grid, preflight, score
from live_backend import NOOP_PATCH
from panel import digest


class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.private = self.root / "official.jsonl"
        self.panel = self.root / "manifest.json"
        self.out = self.root / "run"
        issues = []
        private = []
        for i, family in enumerate(["a", "a", "b"]):
            iid = f"repo-{i}"
            issues.append(
                {"instance_id": iid, "repo_family": family, "docker_image": "demo@sha256:" + "a" * 64}
            )
            private.append({"instance_id": iid, "patch": "reference " + iid})
        self.private.write_text("".join(json.dumps(r) + "\n" for r in private))
        self.manifest = {
            "dataset_sha256": digest(self.private),
            "dev": issues,
            "primary": [],
            "mixed_ids": [],
        }
        atomic_json(self.panel, self.manifest)
        self.identity = {
            "manifest_sha256": digest(self.panel),
            "dataset_sha256": digest(self.private),
            "harness_commit": "0" * 40,
        }
        atomic_json(self.out / "run.json", {"manifest_sha256": digest(self.panel), "grid": "dev"})
        self.args = SimpleNamespace(
            command="grade",
            manifest=self.panel,
            out=self.out,
            dataset=self.private,
            harness=self.root,
            harness_revision="0" * 40,
            workers=2,
            python="python",
            panel="dev",
        )

    def episode_files(self):
        for issue, arm, seed, history in cells(self.manifest, "dev"):
            iid = issue["instance_id"]
            content = f"{iid}/{arm}/{seed}/{history}"
            metadata = dict(
                instance_id=iid,
                repo_family=issue["repo_family"],
                arm=arm,
                seed=seed,
                history_mode=history,
                patch=content,
                patch_sha256=hashlib.sha256(content.encode()).hexdigest(),
                total_generated_tokens=64,
                tool_calls_executed=2,
            )
            atomic_json(row_path(self.out, iid, arm, seed, history), metadata)

    def test_refuses_partial_grid_before_grading(self):
        with self.assertRaisesRegex(ValueError, "Incomplete grid"):
            load_grid(self.panel, self.out)

    def test_history_interaction_sign_and_repo_weight(self):
        rows = []
        for issue, arm, seed, hist in cells(self.manifest, "dev"):
            wins = arm == "weighted_nsp_edits" and hist == "strip" and issue["repo_family"] == "b"
            rows.append(
                dict(
                    instance_id=issue["instance_id"],
                    repo_family=issue["repo_family"],
                    arm=arm,
                    seed=seed,
                    history_mode=hist,
                    resolved=wins,
                )
            )
        (item,) = history_interactions(rows, [("weighted_nsp_edits", "short_edits")])
        self.assertEqual(item["diff_pp"], 50)
        self.assertEqual(item["per_seed_diff_pp"], [50] * 3)

    def test_resume_checks_input_hashes_and_reports_repo_weight(self):
        self.episode_files()

        def grades(_harness, _ds, patches, _out, _workers, _python, *, images):
            self.assertEqual(set(images), set(patches))
            return {iid: iid == "repo-2" for iid in patches}

        with (
            patch("campaign_score.grader_identity", return_value=self.identity),
            patch("campaign_score.grade_batch", side_effect=grades) as g,
        ):
            score(self.args)
            self.assertEqual(g.call_count, 18)
            score(self.args)
            self.assertEqual(g.call_count, 18)
        self.args.command = "audit"
        score(self.args)
        result = json.loads((self.out / "summary.json").read_text())
        summary = result["by_history"]["strip"]["arms"]["weighted_nsp_edits"]
        self.assertEqual(result["episodes"], 54)
        self.assertEqual(summary["repo_equal_rate_pct"], 50)
        self.assertEqual(summary["issue_equal_rate_pct"], 33.33)
        path = row_path(self.out, "repo-0", "short_edits", 42, "strip")
        r = json.loads(path.read_text())
        r["total_generated_tokens"] += 1
        atomic_json(path, r)
        with self.assertRaisesRegex(ValueError, "changed since official scoring"):
            score(self.args)

    def test_preflight_runs_real_noop_instead_of_empty_patch(self):
        def grades(_harness, _ds, patches, _out, _workers, _python, *, images):
            return {k: v.startswith("reference") for k, v in patches.items()}

        with (
            patch("campaign_score.grader_identity", return_value=self.identity),
            patch("campaign_score.grade_batch", side_effect=grades) as g,
        ):
            preflight(self.args)
            self.assertEqual(g.call_count, 2)
            self.assertEqual(set(g.call_args_list[1].args[2].values()), {NOOP_PATCH})
            preflight(self.args)
            self.assertEqual(g.call_count, 2)


if __name__ == "__main__":
    unittest.main()
