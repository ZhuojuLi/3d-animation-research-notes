"""Isolated SWE-bench-Live rollout tools and an independent official patch grader."""
from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import re
import shlex
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any

from inspection_files import decode_file_listing, file_listing_program, list_project_files


NOOP_PATCH = """diff --git a/.nsp-preflight-marker b/.nsp-preflight-marker
new file mode 100644
--- /dev/null
+++ b/.nsp-preflight-marker
@@ -0,0 +1 @@
+NSP baseline environment check
"""


def public_tools() -> list[dict]:
    """Keep the training tool names and expose only operations supported in the container."""
    def tool(name, description, properties, required):
        return {"type": "function", "function": {
            "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        }}

    string = {"type": "string"}
    return [
        tool("bash", "Inspect the project using one operation: pwd, ls [path], ls -R [path] for a list of files, cat FILE, "
             "rg 'literal' [path], git status, git diff or pytest [test_file.py::test]. "
             "For listing Python files, find PATH -type f -name '*.py' with optional cache filtering and sort is supported. Other pipelines and substitutions are unavailable. Paths are relative to the repository.",
             {"command": string}, ["command"]),
        tool("str_replace_editor", "View a file or directory, uniquely replace text, or create a new "
             "file. view_range is inclusive, 1-based; -1 denotes the end.",
             {"command": {"type": "string", "enum": ["view", "str_replace", "create"]},
              "path": string, "old_str": string, "new_str": string, "file_text": string,
              "view_range": {"type": "array", "items": {"type": "integer"}}},
             ["command", "path"]),
        tool("submit", "Submit the present working-tree patch and end the episode.", {}, []),
    ]


def _decode_inspection(command: str, visible_tests: list[str]) -> dict:
    """Translate the small command language to typed operations. Never start a shell."""
    try:
        parts = shlex.split(command)
    except ValueError as exc:
        raise ValueError("malformed tool command") from exc
    listing = decode_file_listing(parts)
    if listing is not None:
        return listing
    if parts == ["pwd"]:
        return {"command": "pwd"}
    if not parts:
        raise ValueError("empty command")
    if parts[0] == "ls":
        args = [p for p in parts[1:] if p not in ("-a", "-l", "-la", "-al", "-1")]
        if len(args) <= 1 and not any(arg.startswith("-") for arg in args):
            return {"command": "list", "path": args[0] if args else "."}
    if parts[0] == "cat" and len(parts) == 2:
        return {"command": "view", "path": parts[1]}
    if parts[0] in ("rg", "grep"):
        args = parts[1:]
        while args and args[0] in ("-n", "-F", "-r", "-rn", "-Rn"):
            args = args[1:]
        if 1 <= len(args) <= 2 and not args[0].startswith("-"):
            return {"command": "search", "pattern": args[0], "path": args[1] if len(args) == 2 else "."}
    if parts in (["git", "status"], ["git", "status", "--short"]):
        return {"command": "status"}
    if parts == ["git", "diff"]:
        return {"command": "diff"}
    if parts[:3] in (["python", "-m", "pytest"], ["python3", "-m", "pytest"]):
        parts = parts[2:]
    if parts[0] == "pytest":
        args = [p for p in parts[1:] if p in ("-q", "-x", "-v", "-vv") or not p.startswith("-")]
        if len(args) == len(parts) - 1:
            targets = [p for p in args if not p.startswith("-")] or list(visible_tests)
            if 0 < len(targets) <= 10:
                return {"command": "test", "targets": targets}
            raise ValueError("choose an existing Python test file (optional ::test_name)")
    raise ValueError("unsupported operation; use ls, cat, rg, git status/diff, or pytest FILE")


def operation_kind(action, visible_tests):
    """Classify a tool attempt with the same dispatch rules used by the live container."""
    name, args = action["name"], action["arguments"]
    if name == "submit":
        return "submit"
    if name == "str_replace_editor":
        return {"view": "inspect", "create": "edit", "str_replace": "edit"}.get(args.get("command"), "unsupported")
    if name == "bash":
        try:
            command = _decode_inspection(args.get("command", ""), visible_tests)["command"]
        except (TypeError, ValueError):
            return "unsupported"
        return "test" if command == "test" else "inspect"
    return "unsupported"


def _repo_operation(request):
    """Runs in the instance image under isolated Python; self-contained for heterogeneous images."""
    import os
    from pathlib import Path
    import re
    import subprocess

    root = Path.cwd().resolve()
    limit = 6000

    def relative(raw):
        if not isinstance(raw, str) or not raw or "\x00" in raw:
            raise ValueError("a path is required")
        candidate = Path(raw)
        if candidate.is_absolute() and candidate.parts[:2] == ("/", "testbed"):
            # Checked-out repos occasionally occupy a child of /testbed.
            if candidate != root and root not in candidate.parents:
                candidate = root.joinpath(*candidate.parts[2:])
        path = (root / candidate).resolve()
        if root not in path.parents and path != root:
            raise ValueError("path outside project")
        rel = path.relative_to(root)
        if ".git" in rel.parts or ".git" in candidate.parts:
            raise ValueError("git metadata is unavailable")
        return path

    def run(argv):
        # Capture only bounded test output in memory, even for verbose tests.
        import tempfile
        with tempfile.TemporaryFile() as log:
            try:
                rc = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, timeout=40,
                                    stdin=subprocess.DEVNULL).returncode
            except subprocess.TimeoutExpired:
                return "[test timed out]"
            n = log.tell()
            log.seek(max(0, n - 12000))
            return "[exit_code=%d]\n%s" % (rc, log.read().decode("utf-8", "replace")[-limit:])

    def read_text(path):
        if not path.is_file() or path.stat().st_size > 1_000_000:
            raise ValueError("expected a regular UTF-8 file up to 1 MB")
        # Preserve line endings when applying an edit.
        return path.read_bytes().decode("utf-8")

    command = request["command"]
    if command == "pwd":
        return str(root)
    if command in ("diff", "status"):
        args = (["diff", "--no-ext-diff", "--no-textconv", "HEAD", "--"]
                if command == "diff" else ["status", "--short"])
        return run(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args])
    if command == "test":
        targets = []
        for target in request["targets"]:
            rawfile, sep, node = target.partition("::")
            path = relative(rawfile)
            if not path.is_file() or not (path.name.startswith("test") or path.name.endswith("_test.py")):
                raise ValueError("select an existing Python test file")
            if path.suffix != ".py" or (node and not re.fullmatch(r"[\w.:\[\]-]+", node)):
                raise ValueError("unsupported Python test target")
            rel = str(path.relative_to(root))
            if subprocess.run(["git", "ls-files", "--error-unmatch", "--", rel],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
                raise ValueError("select a test file from the checked-out project")
            targets.append("./" + rel + (sep + node if sep else ""))
        return run(["python", "-m", "pytest", "-q", "--", *targets])
    path = relative(request.get("path", "."))
    if command == "list_files":
        return list_project_files(root, path, request, limit)
    if command == "list" or (command == "view" and path.is_dir()):
        if not path.is_dir():
            raise ValueError("expected a directory")
        return "\n".join(sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir()
                                if p.name != ".git" and not p.is_symlink()))[:limit]
    if command == "search":
        pattern = request["pattern"]
        if not pattern or len(pattern) > 512:
            raise ValueError("use a literal pattern of 1 to 512 characters")
        if path.is_dir():
            def iter_files():
                for base, dirs, files in os.walk(path, followlinks=False):
                    dirs[:] = sorted(x for x in dirs if x not in
                                     (".git", "__pycache__", ".venv", "venv", "node_modules"))
                    for name in sorted(files):
                        yield Path(base, name)
            candidates = iter_files()
        else:
            candidates = [path]
        matches = []
        for item in candidates:
            if item.is_symlink():
                continue
            try:
                lines = read_text(item).splitlines()
            except (OSError, ValueError):
                continue
            for i, line in enumerate(lines, 1):
                if pattern in line:
                    matches.append("%s:%d:%s" % (item.relative_to(root), i, line[:300]))
                    if len(matches) >= 32:
                        return "\n".join(matches)[:limit]
        return "\n".join(matches)[:limit] or "[no matches]"
    if command == "create":
        text = request.get("file_text")
        if not isinstance(text, str) or len(text) > 100_000:
            raise ValueError("file_text must be a string up to 100,000 characters")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(text.encode("utf-8"))
        # Include additions in the final diff using an intent-to-add entry.
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "add", "-f", "-N", "--",
                        str(path.relative_to(root))], check=True, stdout=subprocess.DEVNULL)
        return "Created " + str(path.relative_to(root))
    text = read_text(path)
    if command == "view":
        lines = text.splitlines()
        span = request.get("view_range")
        if span is None:
            start, end = 1, len(lines)
        else:
            if not isinstance(span, list) or len(span) != 2 or not all(type(x) is int for x in span):
                raise ValueError("view_range must contain two integers")
            start, end = span
            if end == -1:
                end = len(lines)
            if start < 1 or end < start:
                raise ValueError("invalid view_range")
        return "\n".join("%d: %s" % (i+1, lines[i]) for i in
                          range(start-1, min(end, len(lines), start+399)))[:limit]
    if command == "str_replace":
        old, new = request.get("old_str"), request.get("new_str")
        if not isinstance(old, str) or not old or not isinstance(new, str):
            raise ValueError("a nonempty old_str and a string new_str are required")
        if text.count(old) != 1:
            raise ValueError("old_str must occur exactly once")
        changed = text.replace(old, new, 1).encode("utf-8")
        if len(changed) > 1_000_000:
            raise ValueError("edited file exceeds 1 MB")
        path.write_bytes(changed)
        return "Edited " + str(path.relative_to(root))
    raise ValueError("unsupported editor operation")


_TOOL_PROGRAM = "import json,sys\n" + file_listing_program() + "\n" + inspect.getsource(_repo_operation) + """
try:
    print(_repo_operation(json.load(sys.stdin)))
except (OSError, ValueError, TypeError, KeyError) as e:
    print('Tool error:', e)
"""

_CLEAR_VOLUME = """
from pathlib import Path
import shutil
import sys
mounts = {Path(m) for m in sys.argv[2:]}
def clear(directory):
    for item in directory.iterdir():
        if item in mounts:
            continue
        if item.is_symlink() or not item.is_dir():
            item.unlink()
        elif any(item in m.parents for m in mounts):
            clear(item)
        else:
            shutil.rmtree(item)
clear(Path(sys.argv[1]))
"""

_LOCATE = """
from pathlib import Path
p = Path('/testbed')
repos = [p] if (p/'.git').exists() else [
    d for d in sorted(p.iterdir()) if d.is_dir() and (d/'.git').exists()]
if len(repos) != 1:
    raise SystemExit('Expected one SWE-bench-Live checkout under /testbed')
print(repos[0])
"""


def _valid_id(s: Any) -> str:
    if not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", s):
        raise ValueError("invalid official instance ID")
    return s


def default_image(instance_id: str) -> str:
    name = _valid_id(instance_id).replace("__", "_1776_").lower()
    return "starryzhang/sweb.eval.x86_64." + name


class LiveRepository:
    """One independent, offline, disposable task container. Private labels stay in the grader."""
    def __init__(self, instance: dict, *, docker: str = "docker", timeout: int = 55):
        iid = _valid_id(instance["instance_id"])
        self.image = instance.get("docker_image") or default_image(iid)
        self.base_commit = instance["base_commit"]
        if not isinstance(self.image, str) or self.image.startswith("-") or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._:/@-]*", self.image
        ):
            raise ValueError("invalid Docker image")
        if not re.fullmatch(r"[0-9a-fA-F]{40}", self.base_commit):
            raise ValueError("base_commit must be a full Git SHA")
        self.image_id = instance.get("image_id")
        self.visible_tests = instance.get("visible_tests") or []
        if not isinstance(self.visible_tests, list) or not all(isinstance(x, str) for x in self.visible_tests):
            raise ValueError("visible_tests must be a list of repository-visible pytest paths")
        self.instance = instance
        self.name = "nsp-live-" + uuid.uuid4().hex
        self.docker, self.timeout, self.repo = docker, timeout, None

    def _docker(self, args, *, stdin=None, timeout=None):
        cp = subprocess.run([self.docker, *args], input=stdin, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout or self.timeout, check=False)
        if cp.returncode:
            raise RuntimeError("Docker operation failed: " + cp.stderr.decode("utf-8", "replace")[-3000:])
        return cp.stdout.decode("utf-8", "strict")

    def _start(self, image):
        self._docker(["run", "--detach", "--pull", "never", "--name", self.name,
                      "--hostname", "nsp-task", "--network", "none", "--cap-drop", "ALL",
                      "--security-opt", "no-new-privileges:true", "--pids-limit", "256",
                      "--cpus", "2", "--memory", "8g", "--init", "--entrypoint", "/bin/sleep",
                      image, "infinity"])

    def _locate(self):
        self.repo = self._docker(["exec", self.name, "python3", "-I", "-c", _LOCATE]).strip()
        head = self._exec(["git", "rev-parse", "HEAD"]).strip()
        if head.lower() != self.base_commit.lower():
            raise ValueError("image checkout mismatch: expected %s, got %s" % (self.base_commit, head))

    def __enter__(self):
        try:
            if self.image_id:
                actual = self._docker(["image", "inspect", "--format", "{{.Id}}", self.image]).strip()
                if actual != self.image_id:
                    raise ValueError("local image ID differs from frozen ID")
            self._start(self.image)
            self._locate()
            if self.final_patch():
                raise ValueError("task image has tracked changes before the rollout")
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def _copy_volumes_to(self, clone):
        # A Docker commit omits volumes declared by the task image. Copy those volumes
        # into the clone's own anonymous mounts; ordinary writable image layers are already cloned.
        def volumes(box):
            mounts = json.loads(box._docker(["inspect", "--format", "{{json .Mounts}}", box.name])) or []
            if any(m["Type"] != "volume" for m in mounts):
                raise ValueError("Rollouts require private task containers without host bind mounts")
            return {m["Destination"]: m["Name"] for m in mounts}

        original, copied = volumes(self), volumes(clone)
        if original.keys() != copied.keys() or set(original.values()) & set(copied.values()):
            raise ValueError("The fork does not own its own image volumes")
        for mount in sorted(original, key=lambda p: len(Path(p).parts)):
            nested = [x for x in original if Path(mount) in Path(x).parents]
            clone._docker(["exec", clone.name, "python3", "-I", "-c", _CLEAR_VOLUME, mount, *nested])
            with tempfile.TemporaryFile() as archive:
                subprocess.run([self.docker, "cp", "-a", self.name + ":" + mount.rstrip("/") + "/.", "-"],
                               check=True, stdout=archive, timeout=300)
                archive.seek(0)
                subprocess.run([self.docker, "cp", "-a", "-", clone.name + ":" + mount],
                               check=True, stdin=archive, timeout=300)

    @contextlib.contextmanager
    def fork(self, expected_patch):
        """Clone the post-turn-0 root filesystem into a separate offline container at the same path."""
        if not self.repo:
            raise RuntimeError("Fork requires a running task container")
        clone = LiveRepository(self.instance, docker=self.docker, timeout=self.timeout)
        snapshot = "nsp-fork-" + uuid.uuid4().hex
        self._docker(["commit", self.name, snapshot], timeout=300)
        try:
            try:
                clone._start(snapshot)
                self._copy_volumes_to(clone)
                clone._locate()
                if clone.repo != self.repo or clone.final_patch() != expected_patch:
                    raise ValueError("Snapshot path or working tree differs before fork")
                yield clone
            finally:
                clone.__exit__(*sys.exc_info())
        finally:
            self._docker(["image", "rm", snapshot], timeout=120)

    def __exit__(self, kind, value, tb):
        # Docker's CLI can time out while a child is active. Deleting its private container ends it.
        cp = subprocess.run([self.docker, "rm", "-f", "-v", self.name], capture_output=True, timeout=40)
        if cp.returncode and b"No such container" not in cp.stderr and kind is None and self.repo:
            raise RuntimeError("failed to remove rollout container: " + self.name)
        self.repo = None
        return False

    def _exec(self, argv, *, stdin=None):
        if not self.repo:
            raise RuntimeError("container is not open")
        return self._docker(["exec", "-i", "-w", self.repo, self.name, *argv], stdin=stdin)

    def execute_tool(self, tool_call):
        if isinstance(tool_call, dict):
            name, args = tool_call.get("name"), tool_call.get("arguments", {})
        else:
            name, args = tool_call.name, tool_call.arguments
        if not isinstance(args, dict):
            return "Tool error: arguments must be a JSON object", False
        if name == "submit":
            return "Patch submitted.", True
        try:
            if name == "bash":
                request = _decode_inspection(args.get("command", ""), self.visible_tests)
            elif name == "str_replace_editor" and args.get("command") in ("view", "str_replace", "create"):
                request = args
            else:
                raise ValueError("unknown tool or editor operation")
            payload = json.dumps(request).encode("utf-8")
            if len(payload) > 200_000:
                raise ValueError("tool argument too large")
        except (TypeError, ValueError, AttributeError) as exc:
            return "Tool error: " + str(exc), False
        result = self._exec(["python3", "-I", "-c", _TOOL_PROGRAM], stdin=payload)
        return result[:6500], False

    def final_patch(self) -> str:
        # Preserve trailing newline and all hunks. Observations above are size-limited separately.
        return self._exec(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
                           "--no-pager", "diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD", "--"])

    extract_git_diff = final_patch


def grade_batch(harness: Path, dataset: Path, patches: dict[str, str], output: Path,
                workers: int = 4, python: str = sys.executable, *,
                images: dict[str, str] | None = None) -> dict[str, bool]:
    """Grade one manifest slice, one final patch per instance ID, in fresh official environments."""
    harness, dataset, output = Path(harness).resolve(), Path(dataset).resolve(), Path(output).resolve()
    if not (harness / "evaluation/evaluation.py").is_file():
        raise ValueError("harness must point to the official microsoft/SWE-bench-Live checkout")
    if not patches or workers < 1:
        raise ValueError("nonempty predictions and positive worker count required")
    for key, patch in patches.items():
        _valid_id(key)
        if not isinstance(patch, str):
            raise TypeError("patch must be a string")
    if images is not None and set(images) != set(patches):
        raise ValueError("pinned image map must match submitted IDs")
    output.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="official-", dir=output))
    preds = run / "predictions.json"
    preds.write_text(json.dumps({i: {"model_patch": v} for i, v in patches.items()}) + "\n")
    private = run / "official-input.jsonl"
    seen = set()
    with dataset.open(encoding="utf-8") as src, private.open("w", encoding="utf-8") as dst:
        for line in src:
            if not line.strip():
                continue
            row = json.loads(line)
            iid = row["instance_id"]
            if iid not in patches:
                continue
            if iid in seen:
                raise ValueError("duplicate dataset row for " + iid)
            seen.add(iid)
            if images is not None:
                row["docker_image"] = images[iid]
            dst.write(json.dumps(row) + "\n")
    if seen != set(patches):
        raise ValueError("official dataset lacks: " + ", ".join(sorted(set(patches) - seen)))
    logdir = run / "reports"
    with (run / "official.log").open("w") as log:
        cp = subprocess.run([python, "-m", "evaluation.evaluation", "--dataset", str(private),
                             "--platform", "linux", "--patch_dir", str(preds), "--workers", str(workers),
                             "--output_dir", str(logdir), "--overwrite", "0"],
                            cwd=harness, stdout=log, stderr=subprocess.STDOUT, check=False)
    if cp.returncode or not (logdir / "results.json").is_file():
        raise RuntimeError("official grader failed; see " + str(run / "official.log"))
    summary = json.loads((logdir / "results.json").read_text())
    if summary["error_ids"] or summary["incomplete_ids"]:
        raise RuntimeError("official infrastructure errors or incomplete grades; see " + str(logdir))
    success, fail, empty = (set(summary[key]) for key in ("success_ids", "failure_ids", "empty_patch_ids"))
    if (set(summary["submitted_ids"]) != seen or success | fail | empty != seen or
            success & fail or success & empty or fail & empty or
            empty != {k for k,v in patches.items() if not v.strip()}):
        raise RuntimeError("invalid official ledger; see " + str(logdir))
    resolved = {k: k in success for k in sorted(seen)}
    (run / "graded.json").write_text(json.dumps(resolved, indent=2) + "\n")
    return resolved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("grade")
    score.add_argument("--harness", required=True, type=Path)
    score.add_argument("--dataset", required=True, type=Path, help="private official full-row JSONL")
    score.add_argument("--predictions", required=True, type=Path, help="official {ID: {model_patch: ...}} JSON")
    score.add_argument("--images", type=Path, help="optional frozen map of IDs to image references")
    score.add_argument("--output", required=True, type=Path)
    score.add_argument("--workers", default=4, type=int)
    score.add_argument("--python", default=sys.executable, help="interpreter with official evaluator dependencies")
    args = parser.parse_args()
    preds = {k: v["model_patch"] for k, v in json.loads(args.predictions.read_text()).items()}
    images = json.loads(args.images.read_text()) if args.images else None
    print(json.dumps(grade_batch(args.harness, args.dataset, preds, args.output,
                                 args.workers, args.python, images=images), indent=2))


if __name__ == "__main__":
    main()
