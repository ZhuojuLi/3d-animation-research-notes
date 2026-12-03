from pathlib import Path
import shlex
import tempfile
import unittest

from inspection_files import decode_file_listing, list_project_files


class ListingTest(unittest.TestCase):
    def test_trained_listing_returns_reusable_project_paths(self):
        command = 'find /testbed/ -type f -name "*.py" | grep -v "__pycache__" | sort'
        listing = decode_file_listing(shlex.split(command))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src/a.py").touch()
            (root / "README.md").touch()
            (root / "link.py").symlink_to(root / "src/a.py")
            self.assertEqual(list_project_files(root, root, listing, 6000), "src/a.py")

    def test_other_commands_and_unsupported_options(self):
        self.assertIsNone(decode_file_listing(["git", "status"]))
        self.assertEqual(decode_file_listing(["ls", "-R"]), {"command": "list_files", "path": ".", "pattern": "*"})
        self.assertEqual(decode_file_listing(["ls", "-R", "src"])["path"], "src")
        for cmd in ["find . -type f | extra", "find . -type f -name a/b", "find . -type f -delete", "ls -R -X"]:
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                decode_file_listing(shlex.split(cmd))
