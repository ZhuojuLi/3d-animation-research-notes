import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import modelscope_weights as client


class CorpusInstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle = self.root / "bundle"
        self.archive = self.root / client.CORPORA_ARCHIVE
        self.inputs = {name: f'{{"arm":"{name}"}}\n'.encode() for name in client.ASSETS["corpora"]}
        self.members = {f"corpora/{name}.jsonl": data for name, data in self.inputs.items()}
        assets = {name: {"sha256": hashlib.sha256(data).hexdigest()} for name, data in self.inputs.items()}
        for mock in (patch.object(client, "__file__", str(self.root / "modelscope_weights.py")),
                     patch.dict(client.ASSETS, {"corpora": assets, "corpus_archive": {}})):
            mock.start()
            self.addCleanup(mock.stop)
        self.pack()

    def pack(self):
        with tarfile.open(self.archive, "w:gz") as tar:
            for filename, data in self.members.items():
                info = tarfile.TarInfo(filename)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        client.ASSETS["corpus_archive"] = {
            "bytes": self.archive.stat().st_size,
            "sha256": hashlib.sha256(self.archive.read_bytes()).hexdigest(),
        }

    def test_cache_retry_and_preserve_existing_inputs(self):
        client.download_corpora(self.bundle)
        dest = self.bundle / "corpora"
        self.assertEqual(sorted(p.name for p in dest.iterdir()), sorted(f"{key}.jsonl" for key in self.inputs))
        for key, expected in self.inputs.items():
            self.assertEqual((dest / f"{key}.jsonl").read_bytes(), expected)
        keep = (dest / "raw_teacher.jsonl").stat().st_ino
        client.download_corpora(self.bundle)
        (dest / "validation.jsonl").unlink()
        client.download_corpora(self.bundle)
        self.assertEqual(keep, (dest / "raw_teacher.jsonl").stat().st_ino)
        self.assertEqual((dest / "validation.jsonl").read_bytes(), self.inputs["validation"])
        (dest / "raw_teacher.jsonl").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            client.download_corpora(self.bundle)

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

    def test_explicit_archive_path(self):
        alternate = self.archive.rename(self.root / "alternate.tar.gz")
        with self.assertRaises(FileNotFoundError):
            client.download_corpora(self.bundle)
        client.download_corpora(self.bundle, alternate)
        self.assertEqual((self.bundle / "corpora/validation.jsonl").read_bytes(), self.inputs["validation"])

    def test_bundled_archive_is_checked_before_install(self):
        original = self.archive.read_bytes()
        self.archive.write_bytes(original[:-1])
        with self.assertRaisesRegex(ValueError, "size"):
            client.download_corpora(self.bundle)
        self.archive.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            client.download_corpora(self.bundle)
        self.assertFalse((self.bundle / "corpora").exists())
