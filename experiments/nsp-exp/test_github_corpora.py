import hashlib
import io
import json
from pathlib import Path
import os
import stat
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import modelscope_weights as client


class CorpusDownloadTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle = self.root / "bundle"
        self.archive = self.root / client.CORPORA_ARCHIVE
        self.inputs = {name: f'{{"arm":"{name}"}}\n'.encode() for name in client.ASSETS["corpora"]}
        self.members = {f"corpora/{name}.jsonl": data for name, data in self.inputs.items()}
        self.receipt = {"repo": "lzhzju/nsp-h100-round3-corpora", "private": True, "revision": "a" * 40}
        assets = {name: {"sha256": hashlib.sha256(data).hexdigest()} for name, data in self.inputs.items()}
        for mock in (patch.object(client, "__file__", str(self.root / "modelscope_weights.py")),
                     patch.dict(client.ASSETS, {"corpora": assets, "corpus_archive": {}})):
            mock.start()
            self.addCleanup(mock.stop)
        cli = patch.object(client.subprocess, "run", side_effect=self.fetch)
        self.mock_cli = cli.start()
        self.addCleanup(cli.stop)
        self.pack()

    def pack(self):
        with tarfile.open(self.archive, "w:gz") as tar:
            for filename, data in self.members.items():
                info = tarfile.TarInfo(filename)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        self.receipt["files"] = {client.CORPORA_ARCHIVE: {
            "bytes": self.archive.stat().st_size,
            "sha256": hashlib.sha256(self.archive.read_bytes()).hexdigest(),
        }}
        client.ASSETS["corpus_archive"] = dict(self.receipt["files"][client.CORPORA_ARCHIVE])
        (self.root / "github-corpora.json").write_text(json.dumps(self.receipt))

    def fetch(self, args, stdout, check):
        self.assertTrue(check)
        self.assertEqual(args, ["gh", "api", "--hostname", "github.com", "-H", "Accept: application/vnd.github.raw+json",
                                f"repos/{self.receipt['repo']}/contents/{client.CORPORA_ARCHIVE}?ref={self.receipt['revision']}"])
        self.assertEqual(stat.S_IMODE(os.fstat(stdout.fileno()).st_mode), 0o600)
        stdout.write(self.archive.read_bytes())

    def test_cache_retry_and_preserve_existing_inputs(self):
        client.download_corpora(self.bundle)
        dest = self.bundle / "corpora"
        self.assertEqual(sorted(p.name for p in dest.iterdir()), sorted(f"{key}.jsonl" for key in self.inputs))
        for key, expected in self.inputs.items():
            self.assertEqual((dest / f"{key}.jsonl").read_bytes(), expected)
        keep = (dest / "raw_teacher.jsonl").stat().st_ino
        client.download_corpora(self.bundle)
        self.mock_cli.assert_called_once()
        (dest / "validation.jsonl").unlink()
        client.download_corpora(self.bundle)
        self.assertEqual(keep, (dest / "raw_teacher.jsonl").stat().st_ino)
        self.assertEqual((dest / "validation.jsonl").read_bytes(), self.inputs["validation"])
        (dest / "raw_teacher.jsonl").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            client.download_corpora(self.bundle)
        self.assertEqual(self.mock_cli.call_count, 2)

    def test_extra_archive_entry_or_modified_jsonl_never_published(self):
        self.members["../extra"] = b"x"
        self.pack()
        with self.assertRaisesRegex(ValueError, "exactly"):
            client.download_corpora(self.bundle)
        self.assertFalse((self.bundle / "corpora").exists())
        del self.members["../extra"]
        self.members["corpora/validation.jsonl"] += b"x"
        self.pack()
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            client.download_corpora(self.bundle)
        self.assertFalse((self.bundle / "corpora").exists())

    def test_offline_with_missing_release_receipt(self):
        (self.root / "github-corpora.json").unlink()
        with self.assertRaisesRegex(ValueError, "--corpora-archive"):
            client.download_corpora(self.bundle)
        client.download_corpora(self.bundle, self.archive)
        self.assertEqual((self.bundle / "corpora/validation.jsonl").read_bytes(), self.inputs["validation"])
        self.mock_cli.assert_not_called()
