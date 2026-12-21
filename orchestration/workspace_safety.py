"""Safe, bounded reads and atomic writes inside a configured workspace."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path, PureWindowsPath


def _safe_parts(relative: str) -> tuple[str, ...]:
    if not isinstance(relative, str) or not relative.strip():
        raise ValueError("Workspace path must be non-empty relative text")
    normalized = relative.replace("\\", "/")
    windows = PureWindowsPath(relative)
    parts = tuple(normalized.split("/"))
    if (Path(relative).is_absolute() or windows.is_absolute() or windows.drive
            or any(part in ("", ".", "..") for part in parts)):
        raise ValueError("Unsafe workspace-relative path: " + relative[:160])
    return parts


def _workspace_target(
    root: str | Path, relative: str, *, create_parents: bool
) -> tuple[Path, Path, Path] | None:
    workspace = Path(root).resolve()
    if not workspace.is_dir():
        if not create_parents:
            return None
        workspace.mkdir(parents=True, exist_ok=True)
    parts = _safe_parts(relative)
    parent = workspace
    for part in parts[:-1]:
        candidate = parent / part
        if candidate.is_symlink():
            raise ValueError("Refusing symbolic-link workspace directory: " + relative[:160])
        if not candidate.exists():
            if not create_parents:
                return None
            candidate.mkdir()
        if not candidate.is_dir():
            raise ValueError("Workspace path component is not a directory: " + relative[:160])
        resolved = candidate.resolve()
        if workspace not in resolved.parents:
            raise ValueError("Workspace path escaped its root: " + relative[:160])
        parent = candidate
    target = parent / parts[-1]
    if target.is_symlink():
        raise ValueError("Refusing symbolic-link workspace file: " + relative[:160])
    if target.exists() and target.resolve().parent != parent.resolve():
        raise ValueError("Workspace file resolved outside its parent: " + relative[:160])
    return workspace, parent, target


def read_workspace_text(
    root: str | Path,
    relative: str,
    max_chars: int,
    max_bytes: int = 12_000,
) -> str | None:
    """Read a UTF-8 workspace file without following symlinks or unbounded reads."""
    for name, value in (("max_chars", max_chars), ("max_bytes", max_bytes)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(name + " must be a positive integer")
    resolved = _workspace_target(root, relative, create_parents=False)
    if resolved is None:
        return None
    _workspace, _parent, target = resolved
    if not target.exists():
        return None
    if not target.is_file():
        raise ValueError("Workspace evidence is not a regular file: " + relative[:160])
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(target, flags)
        with os.fdopen(descriptor, "rb") as source:
            raw = source.read(max_bytes + 1)
    except OSError as exc:
        raise ValueError("Cannot read workspace evidence: " + relative[:160]) from exc
    if len(raw) > max_bytes:
        raise ValueError("Workspace evidence exceeds its byte limit: " + relative[:160])
    try:
        return raw.decode("utf-8")[:max_chars]
    except UnicodeDecodeError as exc:
        raise ValueError("Workspace evidence is not valid UTF-8: " + relative[:160]) from exc


def write_workspace_text(
    root: str | Path,
    relative: str,
    content: str,
    max_bytes: int = 256_000,
) -> Path:
    """Atomically write UTF-8 text under a workspace without following symlinks."""
    if not isinstance(content, str):
        raise ValueError("Workspace content must be text")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    raw = content.encode("utf-8")
    if len(raw) > max_bytes:
        raise ValueError("Workspace output exceeds its byte limit")
    resolved = _workspace_target(root, relative, create_parents=True)
    assert resolved is not None
    workspace, parent, target = resolved
    if target.exists() and not target.is_file():
        raise ValueError("Workspace output target is not a regular file: " + relative[:160])
    parent_before = parent.resolve()
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=parent, prefix="." + target.name + ".",
            suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = temporary.name
            temporary.write(raw)
            temporary.flush()
            os.fsync(temporary.fileno())
        if parent.is_symlink() or parent.resolve() != parent_before:
            raise ValueError("Workspace output directory changed during write")
        if workspace not in parent.resolve().parents and parent.resolve() != workspace:
            raise ValueError("Workspace output directory escaped its root")
        if target.is_symlink():
            raise ValueError("Refusing symbolic-link workspace output: " + relative[:160])
        os.replace(temporary_path, target)
        temporary_path = None
        return target
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
