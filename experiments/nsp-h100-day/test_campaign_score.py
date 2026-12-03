import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from campaign import DESIGN, HERE, atomic_json, cells, row_path
from campaign_score import compare_repeat, history_interactions, load_grid, preflight, score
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
            "repeat_ids": [],
            "experiment": DESIGN["id"],
            "design_sha256": digest(HERE / "design.json"),
        }
        atomic_json(self.panel, self.manifest)
        self.identity = {
            "manifest_sha256": digest(self.panel),
            "dataset_sha256": digest(self.private),
            "harness_commit": "0" * 40,
        }
        atomic_json(self.out / "run.json", {"manifest_sha256": digest(self.panel), "grid": "dev", "preflight": self.identity})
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
            wins = arm == "v2_projection" and hist == "strip" and issue["repo_family"] == "b"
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
        (item,) = history_interactions(rows, [("v2_projection", "redist_projection")])
        self.assertEqual(item["diff_pp"], 50)
        self.assertEqual(item["per_seed_diff_pp"], [50, 50])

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
            self.assertEqual(g.call_count, 16)
            score(self.args)
            self.assertEqual(g.call_count, 16)
        self.args.command = "audit"
        score(self.args)
        result = json.loads((self.out / "summary.json").read_text())
        summary = result["by_history"]["strip"]["arms"]["v2_projection"]
        self.assertEqual(result["episodes"], 48)
        self.assertEqual(summary["repo_equal_rate_pct"], 50)
        self.assertEqual(summary["issue_equal_rate_pct"], 33.33)
        path = row_path(self.out, "repo-0", "redist_projection", 42, "strip")
        r = json.loads(path.read_text())
        r["total_generated_tokens"] += 1
        atomic_json(path, r)
        with self.assertRaisesRegex(ValueError, "changed since official scoring"):
            score(self.args)

    def test_primary_corrects_jointly_across_histories_and_excludes_the_legacy_arm(self):
        from campaign_score import summarize
        from statistics_paired import holm_adjust
        rows = []
        for i in range(8):
            for seed in DESIGN["paired_training_seeds"]:
                for arm in DESIGN["primary"]["arm_ids"]:
                    for hist in ("preserve", "strip"):
                        passed = arm == "v2_projection" and (hist == "preserve" or i < 4)
                        rows.append(dict(instance_id=str(i), repo_family=str(i), seed=seed, arm=arm,
                                         history_mode=hist, resolved=passed, total_prompt_tokens=0,
                                         patch_nonempty=True, strict_valid_turns=1, total_turns=1,
                                         stop_reason="done"))
        report = summarize(rows, "primary")
        main = [r for h in ("preserve", "strip") for r in report["by_history"][h]["contrasts"]
                if r["right"] != "legacy_projection"]
        self.assertEqual(len(main), 4)
        self.assertEqual([r["p_holm_four"] for r in main], holm_adjust([r["p_exact"] for r in main]))
        self.assertEqual(report["superiority_by_history"], {"preserve": True, "strip": False})
        self.assertNotIn("superiority_by_history", summarize(rows, "repeat"))

    def test_repeat_reports_flips_and_rejects_different_weights(self):
        from contextlib import ExitStack
        first, again = self.root / "first", self.root / "again"
        alias = "v2_projection_s42"
        example = {"arm": "v2_projection", "seed": 42, "history_mode": "preserve", "instance_id": "case"}
        metas = []
        for directory, grid in ((first, "primary"), (again, "repeat")):
            run = {"grid": grid, "weights": {alias: "abc"}, "service": {"devices": ["0"]}, "source_sha256": {"rollout": "v2"}}
            atomic_json(directory / "run.json", run)
            atomic_json(directory / "grades/identity.json", {"run_sha256": digest(directory / "run.json"),
                        "harness_commit": "abc", "dataset_sha256": "def"})
            metas.append((run, {}))
        rows = [[dict(example, resolved=True)], [dict(example, resolved=False)]]
        def compare():
            with ExitStack() as stack:
                stack.enter_context(patch("campaign_score.load_grid", side_effect=metas))
                stack.enter_context(patch("campaign_score.collect_verdicts", side_effect=rows))
                compare_repeat(self.panel, first, again)
        compare()
        cell, = json.loads((again / "rerun_stability.json").read_text())["cells"]
        self.assertEqual((cell["flips"], cell["transitions"]["1_to_0"]), (1, 1))
        metas[1][0]["weights"][alias] = "different"
        with self.assertRaisesRegex(ValueError, "weights differ"):
            compare()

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
