import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from publish_weights import PROJECT_REPO, publish


class RoundPublicationTest(unittest.TestCase):
    def test_round_paths_retry_and_conflicting_release(self):
        api = Mock()
        api.whoami.return_value.username = "project-collaborator"
        api.get_repo.return_value.visibility = 1
        revision = "a" * 40
        api.list_repo_revisions.return_value = [{"Revision": "master", "Sha": revision}]
        prefix = "rounds/02/v1/adapters"
        digest = hashlib.sha256(b"model").hexdigest()
        files = {"weights.json": {"bytes": 5, "sha256": digest}}
        existing = [SimpleNamespace(path="rounds/01/v1/base/weights.json", is_dir=False)]

        def upload(repo, kind, folder, *, path_in_repo, allow_patterns, **kwargs):
            self.assertEqual((repo, kind, path_in_repo, allow_patterns),
                             (PROJECT_REPO, "model", prefix, ["weights.json"]))
            existing.append(SimpleNamespace(path=prefix + "/weights.json", is_dir=False,
                                            sha256=digest, size=5, lfs=None))

        api.upload_folder.side_effect = upload
        api.list_repo_files.side_effect = lambda *args, **kwargs: list(existing)
        sdk = SimpleNamespace(HubApi=lambda **opts: api)
        with tempfile.TemporaryDirectory() as td, patch.dict(sys.modules, {"modelscope_hub": sdk}):
            folder = Path(td)
            args = SimpleNamespace(owner="lzhzju", kind="adapters", round_id="02", version=1,
                                   receipt=folder / "receipt.json")
            publish(args, folder, files)
            self.assertEqual(json.loads(args.receipt.read_text()), {
                "repo": PROJECT_REPO, "revision": revision, "private": True,
                "path_prefix": prefix, "files": files,
            })
            publish(args, folder, files)
            existing[-1].sha256 = "b" * 64
            with self.assertRaisesRegex(ValueError, "Choose a new version"):
                publish(args, folder, files)
            api.upload_folder.assert_called_once()
            api.create_repo.assert_not_called()


if __name__ == "__main__":
    unittest.main()
