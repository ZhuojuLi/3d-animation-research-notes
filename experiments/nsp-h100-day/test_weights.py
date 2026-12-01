"""Public weights-only snapshots and private training bundles share one adapter layout."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import serve
from training import weights


class WeightsOnlyTest(unittest.TestCase):
    def test_inference_and_fit_resume_need_no_private_diagnostics_for_pinned_adapters(self):
        with tempfile.TemporaryDirectory() as td:
            bundle = Path(td)
            (bundle / "base").mkdir()
            base_config = bundle / "base/config.json"
            base_config.write_text("{}")
            recipe = {"base_model_name_or_path": "Qwen/Qwen3-8B", "r": 16, "target_modules": ["k_proj", "q_proj"]}
            recipe_hash = hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            reusable = {}
            for arm, seed in serve.selected_fits("dev"):
                dest = weights.model_dir(bundle, arm, seed)
                (dest / "adapter").mkdir(parents=True)
                tensor = dest / "adapter/adapter_model.safetensors"
                tensor.write_bytes(f"{arm}_{seed}".encode())
                (dest / "adapter/adapter_config.json").write_text(json.dumps(dict(recipe, target_modules=["q_proj", "k_proj"])))
                reusable[dest.name] = {"sha256": {"adapter/adapter_model.safetensors": weights.sha(tensor)}}
            with patch.dict(weights.ASSETS, {"base_sha256": {"config.json": weights.sha(base_config)},
                                            "portable_adapter_config_sha256": recipe_hash, "reusable": reusable}):
                serve.verify_models(bundle, "dev")
                todo = weights.missing(bundle)
                self.assertEqual(len(todo), 21)
                with patch.object(weights.subprocess, "run", side_effect=AssertionError("unwanted refit")):
                    weights.fit_one(bundle, "raw_edits", 123)
                dest = weights.model_dir(bundle, "raw_edits", 123)
                (dest / "adapter/adapter_config.json").write_text(json.dumps(dict(recipe, r=64)))
                with self.assertRaisesRegex(ValueError, "portable adapter config"):
                    weights.check_one(dest, "raw_edits", 123)
                with self.assertRaisesRegex(ValueError, "training receipt"):
                    weights.check_one(dest, "raw_edits", 8191)


if __name__ == "__main__":
    unittest.main()
