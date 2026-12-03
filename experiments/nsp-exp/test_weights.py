import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from training import weights
from serve import selected_fits


class MatchedFitsTest(unittest.TestCase):
    def test_twenty_four_fresh_fits_include_both_raw_recipes(self):
        with tempfile.TemporaryDirectory() as folder:
            jobs = weights.missing(Path(folder))
            self.assertEqual(len(jobs), 24)
            self.assertEqual(set(jobs), set(selected_fits("primary")))
            for seed in weights.SEEDS:
                recipes = [weights.params(arm, seed) for arm in ("v2_projection", "raw_teacher", "redist_projection")]
                self.assertTrue(all(recipe == recipes[0] for recipe in recipes))
                self.assertEqual(recipes[0]["epochs"], 3)
                self.assertEqual(recipes[0]["tool_weight"], 1.5)
                self.assertEqual(recipes[0]["history_strip_prob"], 0.5)
                self.assertIn(("legacy_raw", seed), jobs)
                self.assertEqual(weights.corpus_name("legacy_raw"), "raw_teacher")
                self.assertEqual(weights.params("legacy_raw", seed), dict(
                    recipes[0], epochs=2, history_aug_mode="strip", history_strip_prob=0.0,
                    tool_weight=1.0, end_token_weight=1.0,
                ))

    def test_legacy_receipt_requires_per_epoch_whole_trajectory_action_stream(self):
        arm, seed = "legacy_raw", 42
        cfg = {"peft_type": "LORA", "task_type": "CAUSAL_LM", "r": 16, "lora_alpha": 32}
        diag = {
            "args": dict(weights.params(arm, seed), apply_adaptive_policy=False,
                         train_jsonl="corpora/raw_teacher.jsonl", ref_train_jsonl="corpora/raw_teacher.jsonl",
                         val_jsonl="corpora/validation.jsonl"),
            "adaptive_policy": None, "num_train_samples": 68, "total_opt_steps": 34,
            "logs": [{"step": step, "slot_alphas": {"alpha_think": 1, "alpha_action": 1, "alpha_end": 1}}
                     for step in range(1, 35)],
            "epoch_action_audits": [dict(weights.ASSETS["epoch_action_streams"]["whole_trajectories"], epoch=e)
                                    for e in (1, 2)],
        }
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            (dest / "adapter").mkdir()
            (dest / "adapter/adapter_config.json").write_text(json.dumps(cfg))
            (dest / "adapter/adapter_model.safetensors").write_bytes(b"test fixture")
            weights.write_json(dest / "train_diagnostics.json", diag)
            weights.make_receipt(dest, arm, seed)
            weights.check_one(dest, arm, seed)
            receipt = json.loads((dest / "receipt.json").read_text())
            self.assertEqual(receipt["corpus_sha256"], weights.ASSETS["corpora"]["raw_teacher"]["sha256"])
            diag["epoch_action_audits"][1].update(weights.ASSETS["epoch_action_streams"]["aligned_turn_samples"])
            weights.write_json(dest / "train_diagnostics.json", diag)
            with self.assertRaisesRegex(ValueError, "action-token"):
                weights.make_receipt(dest, arm, seed)

    def test_mismatched_step_weights_rejected_across_matched_arms(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle = Path(folder)
            for arm in ("v2_projection", "raw_teacher"):
                weights.model_dir(bundle, arm, 42).mkdir(parents=True)
            with patch.object(weights, "check_one", side_effect=[[0.5], [0.6]]):
                with self.assertRaisesRegex(ValueError, "paired Stage 2 slot weights"):
                    weights.missing(bundle)

    def test_no_legacy_checkpoint_or_weights_only_shortcut(self):
        with tempfile.TemporaryDirectory() as folder:
            path = weights.model_dir(Path(folder), "v2_projection", 42)
            path.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "training receipt"):
                weights.missing(Path(folder))
