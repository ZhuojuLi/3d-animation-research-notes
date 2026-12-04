import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from campaign import DESIGN, HERE, atomic_json, cells, row_path
from campaign_score import compare_repeat, checksum, load_grid, preflight, score, summarize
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
            turns = [
                dict(turn_index=0, generated_tokens=29, tool_call={"name":"bash","arguments":{"command":"ls"}},
                     tool_status="accepted", operation_kind="inspect", parse_note="ok"),
                dict(turn_index=1, generated_tokens=35, tool_call={"name":"submit","arguments":{}},
                     tool_status="accepted", operation_kind="submit", parse_note="ok"),
            ]
            metadata = dict(
                instance_id=iid,
                repo_family=issue["repo_family"],
                arm=arm,
                seed=seed,
                history_mode=history,
                patch=content,
                patch_sha256=hashlib.sha256(content.encode()).hexdigest(),
                total_generated_tokens=64,
                tool_calls_executed=2, total_turns=2, turns=turns, stop_reason="submitted",
                shared_turn0_sha256=checksum(turns[0]), post_turn0_patch_sha256=hashlib.sha256(b"").hexdigest(),
                logical_repo_path="/testbed", branch_order=["preserve", "strip"],
            )
            atomic_json(row_path(self.out, iid, arm, seed, history), metadata)

    def test_refuses_partial_grid_before_grading(self):
        with self.assertRaisesRegex(ValueError, "Incomplete grid"):
            load_grid(self.panel, self.out)

    def test_fork_and_terminal_action_require_evidence(self):
        self.episode_files()
        path = row_path(self.out, "repo-0", "v2_projection", 42, "strip")
        row = json.loads(path.read_text())
        row["stop_reason"] = "tool_cap_reached"
        atomic_json(path, row)
        with self.assertRaisesRegex(ValueError, "Explicit submit"):
            load_grid(self.panel, self.out)
        row["stop_reason"] = "submitted"
        row["logical_repo_path"] = "/other/checkout"
        atomic_json(path, row)
        with self.assertRaisesRegex(ValueError, "Histories do not share"):
            load_grid(self.panel, self.out)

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
        self.assertEqual(result["development_interface"]["v2_projection"]["shared_starts"], 6)
        self.assertEqual(result["development_interface"]["v2_projection"]["valid_first_views"], 6)
        self.assertEqual(summary["successful_submit"], 2)
        self.assertEqual(summary["repo_equal_rate_pct"], 50)
        self.assertEqual(summary["issue_equal_rate_pct"], 33.33)
        path = row_path(self.out, "repo-0", "redist_projection", 42, "strip")
        r = json.loads(path.read_text())
        r["elapsed_seconds"] = 9.125
        atomic_json(path, r)
        with self.assertRaisesRegex(ValueError, "changed since official scoring"):
            score(self.args)

    def test_primary_mixed_endpoints_and_interaction_direction(self):
        from statistics_paired import holm_adjust
        rows = []
        for i in range(8):
            for seed in DESIGN["paired_training_seeds"]:
                for arm in DESIGN["primary"]["arm_ids"]:
                    for hist in ("preserve", "strip"):
                        submitted = arm == "v2_projection" and hist == "preserve"
                        rows.append(dict(
                            instance_id=str(i), repo_family=str(i), seed=seed, arm=arm,
                            history_mode=hist, resolved=True, successful_submit=submitted, explicitly_submitted=submitted,
                            total_prompt_tokens=5, total_generated_tokens=8 if arm == "redist_projection" else 4,
                            tool_calls_executed=2, patch_nonempty=True, actual_edit=True, any_valid_view=True, strict_valid_turns=2,
                            total_turns=2, stop_reason="submitted" if submitted else "tool_cap_reached",
                        ))
        report = summarize(rows, "primary")
        submit, cost = report["confirmatory_tests"]
        self.assertEqual((submit["metric"], submit["right"], submit["diff_pp"]), ("successful_submit", "legacy_raw", 100))
        self.assertEqual((cost["diff_tokens"], cost["token_ratio"]), (-4, 0.5))
        self.assertEqual(cost["crossed_repo_seed_ci95_token_ratio"], [0.5, 0.5])
        self.assertTrue(submit["supports_direction"] and cost["supports_direction"])
        self.assertEqual([r["p_holm_two"] for r in (submit, cost)],
                         holm_adjust([submit["p_unadjusted"], cost["p_unadjusted"]]))
        interactions = report["secondary_preserve_minus_strip_interactions"]
        specific = {(r["right"], r["metric"]): r for r in interactions}
        self.assertEqual(specific["legacy_raw","successful_submit"]["diff_pp"], 100)
        self.assertEqual(specific["legacy_raw","working_tree"]["diff_pp"], 0)
        self.assertNotIn("confirmatory_tests", summarize(rows, "repeat"))

    def test_sign_flip_verifies_ties_and_bounds_large_rational_grids(self):
        from fractions import Fraction
        from itertools import product
        from statistics_paired import sign_flip
        simple = [Fraction(3, 5), Fraction(-3, 10), Fraction(6, 10), Fraction(0)]
        observed = abs(sum(simple))
        exact = sum(abs(sum(x*s for x, s in zip(simple, z))) >= observed
                    for z in product((-1,1), repeat=len(simple))) / (2 ** len(simple))
        self.assertEqual(sign_flip(simple)["p_unadjusted"], exact)
        large = [Fraction(75_003 + i) for i in range(22)]
        result = sign_flip(large)
        self.assertEqual(result["method"], "monte_carlo_plus_one")
        self.assertEqual(result["draws"], 200_000)
        self.assertEqual(result["p_unadjusted"], (result["extreme_draws"] + 1) / 200001)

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
        rows = [[dict(example, resolved=True, successful_submit=True, total_generated_tokens=52)],
                [dict(example, resolved=False, successful_submit=False, total_generated_tokens=60)]]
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
