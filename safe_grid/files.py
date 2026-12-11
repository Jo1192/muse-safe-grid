"""Safe file writes inside an allowed working directory.

Guards:
- rejects absolute paths outside the allowed root,
- rejects ".." / path traversal and symlink escapes (resolved path must
  stay inside the root),
- rejects writing to ".env" or any "*secret*" / "*.key" / "*.pem" file,
- writes atomically via a temp file + os.replace.
"""

from __future__ import annotations

import json
import os
import tempfile

FORBIDDEN_NAMES = {".env"}
FORBIDDEN_SUFFIXES = (".key", ".pem")
FORBIDDEN_SUBSTRINGS = ("secret",)


class UnsafePathError(ValueError):
    pass


def resolve_safe_path(root: str, rel_path: str) -> str:
    """Resolve rel_path inside root. Raises UnsafePathError on any escape."""
    if os.path.isabs(rel_path):
        raise UnsafePathError("absolute paths are not allowed")
    root_real = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(root_real, rel_path))
    if candidate != root_real and not candidate.startswith(root_real + os.sep):
        raise UnsafePathError(f"path escapes the allowed directory: {rel_path!r}")
    name = os.path.basename(candidate).lower()
    if name in FORBIDDEN_NAMES:
        raise UnsafePathError(f"refusing to write forbidden file: {name}")
    if name.endswith(FORBIDDEN_SUFFIXES) or any(s in name for s in FORBIDDEN_SUBSTRINGS):
        raise UnsafePathError(f"refusing to write secret-like file: {name}")
    return candidate


def write_text(root: str, rel_path: str, content: str) -> str:
    """Atomically write text inside root. Returns the resolved path."""
    path = resolve_safe_path(root, rel_path)
    os.makedirs(os.path.dirname(path) or root, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".safe-grid-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def verify_syntax(path: str, content: str) -> tuple[bool, str]:
    """Best-effort syntax check for .py (compile) and .json (parse)."""
    if path.endswith(".py"):
        try:
            compile(content, path, "exec")
        except SyntaxError as exc:
            return False, f"python syntax error: {exc}"
    elif path.endswith(".json"):
        try:
            json.loads(content)
        except json.JSONDecodeError as exc:
            return False, f"json error: {exc}"
    return True, "ok"
