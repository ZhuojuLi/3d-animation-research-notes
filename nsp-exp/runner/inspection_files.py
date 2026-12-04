"""Translate supported read-only repository listings into a single typed operation."""

import inspect
import re


def decode_file_listing(parts):
    if parts[:2] == ["ls", "-R"]:
        if len(parts) > 3 or (len(parts) == 3 and parts[2].startswith("-")):
            raise ValueError("Use ls -R with one optional repository path")
        return {"command": "list_files", "path": parts[2] if len(parts) == 3 else ".", "pattern": "*"}
    if not parts or parts[0] != "find":
        return None
    if len(parts) < 4 or parts[2:4] != ["-type", "f"]:
        raise ValueError("Use find PATH -type f with an optional filename filter")
    pattern = "*"
    suffix = parts[4:]
    if suffix[:1] == ["-name"]:
        if len(suffix) < 2 or not re.fullmatch(r"[\w.*?-]{1,100}", suffix[1]):
            raise ValueError("Use a filename pattern without directories")
        pattern, suffix = suffix[1], suffix[2:]
    if suffix[:4] == ["|", "grep", "-v", "__pycache__"]:
        suffix = suffix[4:]
    if suffix not in ([], ["|", "sort"]):
        raise ValueError("Unsupported find options")
    return {"command": "list_files", "path": parts[1], "pattern": pattern}


def list_project_files(root, path, request, limit):
    """Embed in the task container. Paths always use the logical checkout root."""
    from fnmatch import fnmatchcase
    from pathlib import Path
    import os

    if not path.is_dir():
        raise ValueError("expected a directory")
    entries = []
    size = 0
    for base, dirs, names in os.walk(path, followlinks=False):
        current = Path(base)
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__", ".venv", "venv", "node_modules")
                         and not (current / d).is_symlink())
        for name in sorted(names):
            candidate = current / name
            if candidate.is_symlink() or not candidate.is_file() or not fnmatchcase(name, request["pattern"]):
                continue
            relative = candidate.relative_to(root).as_posix()
            entries.append(relative)
            size += len(relative) + 1
            if size >= limit:
                return "\n".join(sorted(entries))[:limit]
    return "\n".join(sorted(entries)) or "(no matching files)"


def file_listing_program():
    return inspect.getsource(list_project_files) + "\n"
