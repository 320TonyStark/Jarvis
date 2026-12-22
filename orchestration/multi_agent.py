#!/usr/bin/env python3
"""Isolated Git worktrees and exclusive file-scope reservations for AI agents.

This module does not call model APIs or merge code. It gives each agent a
separate branch/worktree and refuses overlapping active file ownership.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import tempfile
import subprocess
from pathlib import Path, PurePosixPath
from typing import Iterable

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
PROTECTED_PATH_NAMES = {".git", ".jarvis", ".env", ".env.local", ".env.production",
                        ".env.development", ".env.test", ".ssh", ".aws", "secrets",
                        "credentials", "id_rsa", "id_ed25519"}


class CoordinationError(RuntimeError):
    """An assignment would violate workspace or file-ownership rules."""


def _run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args], check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        timeout=60,
    )
    if result.returncode:
        raise CoordinationError(result.stderr.strip()[:1000] or "Git command failed")
    return result.stdout.strip()


def _safe_id(value: str, label: str) -> str:
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise CoordinationError(f"{label} must be a lowercase slug (letters, numbers, _ or -)")
    return value


def normalize_scopes(scopes: Iterable[str]) -> list[str]:
    """Require explicit repo-relative roots; wildcards are intentionally disallowed."""
    normalized: set[str] = set()
    for raw in scopes:
        if not isinstance(raw, str) or not raw.strip() or "\\" in raw:
            raise CoordinationError("Every owned path must be a non-empty POSIX relative path")
        path = PurePosixPath(raw)
        raw_parts = raw.split("/")
        if path.is_absolute() or any(part in ("", ".", "..") for part in raw_parts):
            raise CoordinationError(f"Unsafe owned path: {raw[:120]}")
        if any(char in raw for char in "*?[]"):
            raise CoordinationError("Ownership scopes must be explicit paths, not glob patterns")
        if any(part.lower() in PROTECTED_PATH_NAMES for part in raw_parts):
            raise CoordinationError("Ownership scopes cannot include protected credential or Git paths")
        normalized.add(path.as_posix().rstrip("/"))
    if not normalized:
        raise CoordinationError("At least one owned path is required")
    result = sorted(normalized)
    for i, first in enumerate(result):
        for second in result[i + 1:]:
            if second.startswith(first + "/"):
                raise CoordinationError(f"Redundant nested ownership scopes: {first} and {second}")
    return result


def scopes_overlap(left: list[str], right: list[str]) -> bool:
    for a in left:
        for b in right:
            if a == b or a.startswith(b + "/") or b.startswith(a + "/"):
                return True
    return False


class MultiAgentCoordinator:
    """Persistent assignment ledger backed by SQLite; one active owner per path."""

    def __init__(self, repo: str | Path, database: str | Path | None = None):
        self.repo = Path(repo).resolve()
        if not (self.repo / ".git").exists():
            raise CoordinationError("repo must be the root of a Git working repository")
        self.root = Path(_run_git(self.repo, "rev-parse", "--show-toplevel")).resolve()
        self.database = Path(database).resolve() if database else self.root / ".jarvis" / "multi_agent.sqlite3"
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS assignments (
                    task_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    branch TEXT NOT NULL UNIQUE,
                    worktree TEXT NOT NULL UNIQUE,
                    base_ref TEXT NOT NULL,
                    scopes_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('active','released')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS assignments_status_idx ON assignments(status)")

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        return db

    def create(self, agent_id: str, task_id: str, scopes: Iterable[str],
               base_ref: str = "HEAD") -> dict:
        agent = _safe_id(agent_id, "agent_id")
        task = _safe_id(task_id, "task_id")
        owned = normalize_scopes(scopes)
        branch = f"agents/{agent}/{task}"
        if not isinstance(base_ref, str) or not base_ref.strip() or len(base_ref) > 255:
            raise CoordinationError("base_ref must be a non-empty Git ref or commit")
        base_sha = _run_git(self.root, "rev-parse", "--verify", base_ref + "^{commit}")
        worktree = (self.root / ".jarvis" / "worktrees" / f"{agent}-{task}").resolve()
        if self.root not in worktree.parents:
            raise CoordinationError("Worktree path escaped repository")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT * FROM assignments WHERE status='active'").fetchall()
            for row in active:
                other = json.loads(row["scopes_json"])
                if scopes_overlap(owned, other):
                    raise CoordinationError(
                        f"File ownership conflict with agent {row['agent_id']} "
                        f"(task {row['task_id']}): {', '.join(other)}"
                    )
            if db.execute("SELECT 1 FROM assignments WHERE task_id=?", (task,)).fetchone():
                raise CoordinationError("task_id has already been assigned; use a new task ID")
            if worktree.exists() or worktree.is_symlink():
                raise CoordinationError("Worktree directory already exists; inspect it before reuse")
            worktree.parent.mkdir(parents=True, exist_ok=True)
            created = False
            try:
                _run_git(self.root, "worktree", "add", "-b", branch, str(worktree), base_sha)
                created = True
                db.execute(
                    "INSERT INTO assignments(agent_id,task_id,branch,worktree,base_ref,scopes_json,status) "
                    "VALUES(?,?,?,?,?,?, 'active')",
                    (agent, task, branch, str(worktree), base_sha, json.dumps(owned)),
                )
                db.commit()
            except Exception:
                if created:
                    subprocess.run(
                        ["git", "-C", str(self.root), "worktree", "remove", "--force", str(worktree)],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60,
                    )
                    subprocess.run(
                        ["git", "-C", str(self.root), "branch", "-D", branch],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60,
                    )
                raise
        return {"agent_id": agent, "task_id": task, "branch": branch,
                "worktree": str(worktree), "base_sha": base_sha, "owned_paths": owned}

    def validate(self, task_id: str) -> dict:
        row = self._assignment(task_id)
        worktree = Path(row["worktree"])
        if worktree.is_symlink() or not worktree.is_dir():
            raise CoordinationError("Assigned worktree is missing or unsafe")
        changed_text = _run_git(worktree, "diff", "--name-only", "-z", row["base_ref"])
        untracked_text = _run_git(worktree, "ls-files", "--others", "--exclude-standard", "-z")
        changed = sorted({path for path in (changed_text + "\0" + untracked_text).split("\0") if path})
        scopes = json.loads(row["scopes_json"])
        unauthorized = [
            path for path in changed
            if not any(path == scope or path.startswith(scope.rstrip("/") + "/") for scope in scopes)
        ]
        return {"task_id": task_id, "agent_id": row["agent_id"],
                "changed_files": changed, "unauthorized_files": unauthorized,
                "valid": not unauthorized}


    def list_assignments(self, status: str = "active", limit: int = 50) -> list[dict]:
        if status not in {"active", "released", "all"}:
            raise CoordinationError("status must be active, released, or all")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise CoordinationError("limit must be an integer from 1 to 100")
        with self._connect() as db:
            if status == "all":
                rows = db.execute(
                    "SELECT * FROM assignments ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM assignments WHERE status=? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
        return [{
            "task_id": row["task_id"],
            "agent_id": row["agent_id"],
            "branch": row["branch"],
            "worktree": row["worktree"],
            "base_sha": row["base_ref"],
            "owned_paths": json.loads(row["scopes_json"]),
            "status": row["status"],
            "created_at": row["created_at"],
        } for row in rows]

    def _assignment(self, task_id: str) -> sqlite3.Row:
        task = _safe_id(task_id, "task_id")
        with self._connect() as db:
            row = db.execute("SELECT * FROM assignments WHERE task_id=?", (task,)).fetchone()
        if row is None:
            raise CoordinationError("Unknown task assignment")
        if row["status"] != "active":
            raise CoordinationError("Task assignment is released; files are read-only")
        worktree = Path(row["worktree"])
        if worktree.is_symlink() or not worktree.is_dir():
            raise CoordinationError("Assigned worktree is missing or unsafe")
        return row

    def _owned_file(self, row: sqlite3.Row, relative_path: str) -> Path:
        if (not isinstance(relative_path, str) or not relative_path
                or len(relative_path) > 240 or "\\\\" in relative_path
                or any(ord(char) < 32 or ord(char) == 127 for char in relative_path)):
            raise CoordinationError("File path must be a safe relative POSIX path")
        parts = relative_path.split("/")
        path = PurePosixPath(relative_path)
        if path.is_absolute() or any(part in ("", ".", "..") for part in parts):
            raise CoordinationError("Unsafe relative file path")
        if any(part.lower() in PROTECTED_PATH_NAMES for part in parts):
            raise CoordinationError("Protected credential and Git paths cannot be accessed by agents")
        scopes = json.loads(row["scopes_json"])
        if not any(relative_path == scope or relative_path.startswith(scope.rstrip("/") + "/")
                   for scope in scopes):
            raise CoordinationError("File is outside this agent's reserved paths")
        root = Path(row["worktree"]).resolve()
        target = root.joinpath(*parts)
        cursor = root
        for part in parts[:-1]:
            cursor = cursor / part
            if cursor.is_symlink():
                raise CoordinationError("Refusing to traverse a symbolic link")
        if target.is_symlink():
            raise CoordinationError("Refusing to read or overwrite a symbolic link")
        resolved_parent = target.parent.resolve()
        if resolved_parent != root and root not in resolved_parent.parents:
            raise CoordinationError("File path escaped the assigned worktree")
        return target

    def list_files(self, task_id: str, path_prefix: str | None = None,
                   limit: int = 100) -> dict:
        row = self._assignment(task_id)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise CoordinationError("limit must be an integer from 1 to 200")
        scopes = json.loads(row["scopes_json"])
        if path_prefix is not None and not isinstance(path_prefix, str):
            raise CoordinationError("path_prefix must be text")
        if path_prefix is not None:
            prefix_target = self._owned_file(row, path_prefix.rstrip("/"))
            if prefix_target.is_symlink():
                raise CoordinationError("Refusing to traverse a symbolic link")
            if not prefix_target.exists():
                raise CoordinationError("Directory or file does not exist in the assigned worktree")
            roots = [prefix_target]
        else:
            roots = [self._owned_file(row, scope) for scope in scopes]
        ignored = PROTECTED_PATH_NAMES | {"node_modules", ".venv", "__pycache__",
                   "Binaries", "DerivedDataCache", "Intermediate", "Saved"}
        found: set[str] = set()
        worktree = Path(row["worktree"]).resolve()
        for root in roots:
            candidates = [root] if root.is_file() else root.rglob("*") if root.is_dir() else []
            for candidate in candidates:
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                relative = candidate.relative_to(worktree).as_posix()
                parts = Path(relative).parts
                if any(part in ignored for part in parts):
                    continue
                found.add(relative)
                if len(found) > limit:
                    break
            if len(found) > limit:
                break
        ordered = sorted(found)
        return {"task_id": task_id, "files": ordered[:limit], "count": min(len(ordered), limit),
                "truncated": len(ordered) > limit}

    def read_file(self, task_id: str, relative_path: str) -> dict:
        row = self._assignment(task_id)
        target = self._owned_file(row, relative_path)
        if not target.is_file():
            raise CoordinationError("File does not exist in the assigned worktree")
        try:
            raw = target.read_bytes()
            if len(raw) > 40_000:
                raise CoordinationError("File exceeds the 40 KB read limit")
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CoordinationError("Only UTF-8 text files can be read through this tool") from exc
        return {"task_id": task_id, "path": relative_path, "content": content,
                "size_bytes": len(raw)}

    def write_files(self, task_id: str, files: list[dict]) -> dict:
        row = self._assignment(task_id)
        if not isinstance(files, list) or not 1 <= len(files) <= 12:
            raise CoordinationError("files must contain between 1 and 12 entries")
        seen: set[str] = set()
        total = 0
        prepared = []
        for item in files:
            if not isinstance(item, dict) or set(item) != {"path", "content"}:
                raise CoordinationError("Each file must contain exactly path and content")
            relative = item["path"]
            content = item["content"]
            if not isinstance(relative, str):
                raise CoordinationError("File path must be text")
            if not isinstance(content, str) or not content.strip():
                raise CoordinationError("File content must be non-empty UTF-8 text")
            if relative in seen:
                raise CoordinationError("Duplicate file path: " + str(relative)[:120])
            seen.add(relative)
            encoded = content.encode("utf-8")
            if len(encoded) > 40_000:
                raise CoordinationError("File exceeds the 40 KB write limit: " + str(relative)[:120])
            total += len(encoded)
            if total > 120_000:
                raise CoordinationError("Batch exceeds the 120 KB total write limit")
            target = self._owned_file(row, relative)
            prepared.append((target, content))
        written = []
        for target, content in prepared:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Re-check after directory creation to catch symlinked parents.
            target = self._owned_file(row, target.relative_to(Path(row["worktree"])).as_posix())
            temporary_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", newline="", dir=target.parent,
                    prefix=".jarvis-agent-", suffix=".tmp", delete=False
                ) as temporary:
                    temporary.write(content)
                    temporary_path = temporary.name
                os.replace(temporary_path, target)
            finally:
                if temporary_path and os.path.exists(temporary_path):
                    os.unlink(temporary_path)
            written.append(target.relative_to(Path(row["worktree"])).as_posix())
        return {"task_id": task_id, "written_files": written,
                "total_bytes": total, "status": "written_uncommitted"}

    def diff(self, task_id: str) -> dict:
        row = self._assignment(task_id)
        validation = self.validate(task_id)
        result = subprocess.run(
            ["git", "-C", row["worktree"], "diff", "--no-ext-diff",
             "--unified=3", row["base_ref"]],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=60,
        )
        if result.returncode:
            raise CoordinationError(result.stderr.strip()[:1000] or "Git diff failed")
        patch = result.stdout
        untracked = _run_git(Path(row["worktree"]), "ls-files", "--others", "--exclude-standard", "-z")
        for relative in (path for path in untracked.split("\0") if path):
            if any(relative == scope or relative.startswith(scope.rstrip("/") + "/")
                   for scope in json.loads(row["scopes_json"])):
                extra = subprocess.run(
                    ["git", "-C", row["worktree"], "diff", "--no-index",
                     "--no-ext-diff", "--unified=3", "--", "/dev/null", relative],
                    check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, timeout=60,
                )
                if extra.returncode not in (0, 1):
                    raise CoordinationError(extra.stderr.strip()[:1000] or "Untracked file diff failed")
                patch += extra.stdout
        if len(patch.encode("utf-8")) > 100_000:
            patch = patch[:100_000] + "\n[diff truncated at 100 KB]"
        return {"task_id": task_id, "patch": patch, "validation": validation}

    def release(self, task_id: str) -> None:
        task = _safe_id(task_id, "task_id")
        with self._connect() as db:
            changed = db.execute(
                "UPDATE assignments SET status='released' WHERE task_id=? AND status='active'",
                (task,),
            ).rowcount
            if changed != 1:
                raise CoordinationError("No active assignment found for task")
            db.commit()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--db", default=None)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("--agent", required=True)
    create.add_argument("--task", required=True)
    create.add_argument("--base", default="HEAD")
    create.add_argument("--paths", nargs="+", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("--task", required=True)
    release = sub.add_parser("release")
    release.add_argument("--task", required=True)
    args = parser.parse_args(argv)
    try:
        manager = MultiAgentCoordinator(args.repo, args.db)
        if args.command == "create":
            result = manager.create(args.agent, args.task, args.paths, args.base)
        elif args.command == "validate":
            result = manager.validate(args.task)
        else:
            manager.release(args.task)
            result = {"task_id": args.task, "status": "released"}
        print(json.dumps(result, indent=2))
        return 0 if result.get("valid", True) else 1
    except (CoordinationError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
