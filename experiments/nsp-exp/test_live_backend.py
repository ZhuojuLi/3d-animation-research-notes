import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import live_backend as backend


class RepositoryToolsTest(unittest.TestCase):
    def test_trained_names_dispatch_without_shell(self):
        self.assertEqual([t["function"]["name"] for t in backend.public_tools()],
                         ["bash", "str_replace_editor", "submit"])
        self.assertEqual(backend._decode_inspection("rg -n 'two words' src", []),
                         {"command": "search", "pattern": "two words", "path": "src"})
        for cmd in ["bash -c echo", "git log", "cat foo | cat", "pytest -c /tmp/config"]:
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                backend._decode_inspection(cmd, [])
        self.assertEqual(backend._decode_inspection("python -m pytest -q", ["tests/test_x.py"]),
                         {"command": "test", "targets": ["tests/test_x.py"]})

    def test_image_and_commit_checked(self):
        self.assertEqual(backend.default_image("A__issue-1"), "starryzhang/sweb.eval.x86_64.a_1776_issue-1")
        with self.assertRaises(ValueError):
            backend.LiveRepository({"instance_id": "x", "base_commit": "main"})
        box = backend.LiveRepository({"instance_id": "x", "base_commit": "a"*40})
        with patch.object(box, "_docker", side_effect=["ignored", "/testbed", "b"*40]), \
                patch.object(backend.subprocess, "run") as run:
            run.return_value.returncode = 0
            with self.assertRaisesRegex(ValueError, "checkout mismatch"):
                box.__enter__()
            self.assertIn("rm", run.call_args.args[0])

    def test_container_fork_preserves_path_and_cleans_up(self):
        original = backend.LiveRepository({"instance_id": "toy", "base_commit": "a" * 40})
        original.repo = "/testbed/toy"
        clone = MagicMock()
        clone.repo = original.repo
        clone.final_patch.return_value = "edited"
        with (patch.object(backend, "LiveRepository", return_value=clone),
              patch.object(original, "_docker") as docker,
              patch.object(original, "_copy_volumes_to") as volumes):
            with self.assertRaisesRegex(RuntimeError, "generation failed"):
                with original.fork("edited") as copy:
                    self.assertIs(copy, clone)
                    raise RuntimeError("generation failed")
            snapshot = docker.call_args_list[0].args[0][2]
            self.assertEqual(docker.call_args_list[0].args[0][:2], ["commit", original.name])
            clone._start.assert_called_once_with(snapshot)
            volumes.assert_called_once_with(clone)
            clone.__exit__.assert_called_once()
            self.assertEqual(docker.call_args_list[-1].args[0], ["image", "rm", snapshot])

    @unittest.skipUnless(os.getenv("NSP_FORK_TEST_MANIFEST"), "requires a frozen dev manifest and target Docker")
    def test_target_docker_fork(self):
        import uuid

        manifest = json.loads(Path(os.environ["NSP_FORK_TEST_MANIFEST"]).read_text())
        case = manifest["dev"][0]
        probe = ".nsp_fork_probe_" + uuid.uuid4().hex
        with backend.LiveRepository(case) as base:
            def edit(box, **args):
                obs, done = box.execute_tool({"name": "str_replace_editor", "arguments": args})
                self.assertFalse(done)
                self.assertFalse(obs.startswith("Tool error:"), obs)
                return obs
            path = base.repo + "/" + probe
            edit(base, command="create", path=path, file_text="first action")
            state = base.final_patch()
            with base.fork(state) as fork:
                self.assertEqual(fork.repo, base.repo)
                self.assertIn("first action", edit(fork, command="view", path=path))
                edit(fork, command="str_replace", path=path, old_str="first action", new_str="branch edit")
                self.assertNotEqual(fork.final_patch(), state)
            self.assertIn("first action", edit(base, command="view", path=path))
            self.assertEqual(base.final_patch(), state)

    def test_in_container_program_and_resulting_diff(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory, "project")
            root.mkdir()

            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args])

            git("init", "-q")
            (root / "file spaced.py").write_bytes(b"x = 1\r\n")
            git("add", "file spaced.py")
            git("-c", "user.email=test@example.org", "-c", "user.name=T", "commit", "-qm", "fixture")

            def tool(**kwargs):
                return subprocess.check_output([sys.executable, "-I", "-c", backend._TOOL_PROGRAM],
                                               input=json.dumps(kwargs).encode(), cwd=root).decode().strip()

            self.assertEqual(tool(command="view", path="file spaced.py", view_range=[1, -1]), "1: x = 1")
            self.assertIn("file spaced.py:1", tool(command="search", path=".", pattern="x ="))
            self.assertIn("Edited", tool(command="str_replace", path="file spaced.py", old_str="x = 1", new_str="x = 2"))
            self.assertEqual((root / "file spaced.py").read_bytes(), b"x = 2\r\n")
            self.assertIn("Tool error", tool(command="str_replace", path="file spaced.py", old_str="no", new_str="si"))
            self.assertIn("Created", tool(command="create", path="src/new.py", file_text="pass\n"))
            self.assertIn(b"new file mode", git("diff", "HEAD"))
            (root / "out").symlink_to(Path(directory))
            for path in ("../file", "out/secret", ".git/config"):
                self.assertIn("Tool error", tool(command="view", path=path))


class GraderTest(unittest.TestCase):
    def run_fixture(self, tmp, broken=False):
        root = Path(tmp)
        evaluation = root / "upstream" / "evaluation"
        evaluation.mkdir(parents=True)
        (evaluation / "__init__.py").touch()
        code = """import json,sys
from pathlib import Path
arg = lambda name: sys.argv[sys.argv.index(name)+1]
rows = [json.loads(line) for line in Path(arg('--dataset')).read_text().splitlines()]
pred = json.loads(Path(arg('--patch_dir')).read_text())
assert {r['instance_id'] for r in rows} == set(pred)
assert all(r['test_patch'] and r['docker_image'].startswith('frozen@') for r in rows)
out = Path(arg('--output_dir')); out.mkdir()
res = {'submitted_ids':['x','y'], 'success_ids':['x'], 'failure_ids':[], 'empty_patch_ids':['y'],
       'incomplete_ids':[], 'error_ids':[]}
"""
        code += "res['error_ids'] = ['x']\n" if broken else ""
        code += "(out/'results.json').write_text(json.dumps(res))\n"
        (evaluation / "evaluation.py").write_text(code)
        source = root / "dataset.jsonl"
        source.write_text("".join(json.dumps({"instance_id": key, "test_patch":"secret"})+"\n"
                                  for key in ["x", "y", "not_selected"]))
        return backend.grade_batch(evaluation.parent, source, {"x": "patch", "y": ""}, root / "output",
                                   images={"x":"frozen@x", "y":"frozen@y"})

    def test_official_shape_and_private_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_fixture(tmp), {"x": True, "y": False})

    def test_infra_errors_are_not_model_failures(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(RuntimeError, "infrastructure"):
            self.run_fixture(tmp, broken=True)


if __name__ == "__main__":
    unittest.main()
