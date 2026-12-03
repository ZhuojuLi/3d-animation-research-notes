import tempfile
import unittest
from pathlib import Path
from training import weights
from serve import selected_fits


class MatchedFitsTest(unittest.TestCase):
    def test_all_twenty_four_fresh_fits_use_the_same_recipe_within_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            jobs = weights.missing(Path(folder))
            self.assertEqual(len(jobs), 24)
            self.assertEqual(set(jobs), set(selected_fits("primary")))
            for seed in weights.SEEDS:
                recipes = [weights.params(arm, seed) for arm in weights.ARM_CORPUS]
                self.assertTrue(all(recipe == recipes[0] for recipe in recipes))
                self.assertEqual(recipes[0]["epochs"], 3)
                self.assertEqual(recipes[0]["tool_weight"], 1.5)
                self.assertEqual(recipes[0]["history_strip_prob"], 0.5)

    def test_no_legacy_checkpoint_or_weights_only_shortcut(self):
        with tempfile.TemporaryDirectory() as folder:
            path = weights.model_dir(Path(folder), "v2_projection", 42)
            path.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "training receipt"):
                weights.missing(Path(folder))
