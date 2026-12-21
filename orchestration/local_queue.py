#!/usr/bin/env python3
"""Small SQLite task queue for local orchestration smoke tests.

This is infrastructure plumbing, not an AI agent or model runner. It provides
durable task records and atomic leases so a future worker can be connected
behind a narrow, testable interface.
"""
from __future__ import annotations

import argparse
import json
from contextlib import contextmanager
import sqlite3
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable

DEFAULT_DB = Path(__file__).with_name("local_tasks.sqlite3")


class QueueError(RuntimeError):
    """Raised for invalid queue operations."""


class LocalTaskQueue:
    def __init__(self, database: str | Path = DEFAULT_DB):
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        try:
            yield db
        finally:
            db.close()

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    dedupe_key TEXT,
                    title TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                        ('queued', 'leased', 'completed', 'failed')),
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    lease_owner TEXT,
                    lease_until REAL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    result TEXT,
                    error TEXT
                )
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(tasks)")}
            if "dedupe_key" not in columns:
                db.execute("ALTER TABLE tasks ADD COLUMN dedupe_key TEXT")
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS tasks_dedupe_key_idx "
                "ON tasks(dedupe_key) WHERE dedupe_key IS NOT NULL"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS tasks_ready_idx "
                "ON tasks(status, created_at)"
            )
            db.execute("""
                CREATE TABLE IF NOT EXISTS task_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    details TEXT NOT NULL
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS task_events_task_idx "
                "ON task_events(task_id, id)"
            )

            # Older queue databases used a CHECK constraint without "cancelled".
            # Rebuild the parent table with foreign-key checks temporarily disabled
            # so existing task event history remains attached to the same task IDs.
            schema_row = db.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
            ).fetchone()
            if schema_row and "'cancelled'" not in (schema_row["sql"] or ""):
                db.execute("PRAGMA foreign_keys = OFF")
                db.execute("BEGIN IMMEDIATE")
                db.execute("""
                    CREATE TABLE tasks_new (
                        id TEXT PRIMARY KEY,
                        dedupe_key TEXT,
                        title TEXT NOT NULL,
                        payload TEXT NOT NULL,
                        status TEXT NOT NULL CHECK(status IN
                            ('queued', 'leased', 'completed', 'failed', 'cancelled')),
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL,
                        lease_owner TEXT,
                        lease_until REAL,
                        attempts INTEGER NOT NULL DEFAULT 0,
                        result TEXT,
                        error TEXT
                    )
                """)
                db.execute("""
                    INSERT INTO tasks_new
                    (id, dedupe_key, title, payload, status, created_at, updated_at,
                     lease_owner, lease_until, attempts, result, error)
                    SELECT id, dedupe_key, title, payload, status, created_at, updated_at,
                           lease_owner, lease_until, attempts, result, error
                    FROM tasks
                """)
                db.execute("DROP TABLE tasks")
                db.execute("ALTER TABLE tasks_new RENAME TO tasks")
                db.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS tasks_dedupe_key_idx "
                    "ON tasks(dedupe_key) WHERE dedupe_key IS NOT NULL"
                )
                db.execute(
                    "CREATE INDEX IF NOT EXISTS tasks_ready_idx "
                    "ON tasks(status, created_at)"
                )
                db.commit()
                db.execute("PRAGMA foreign_keys = ON")

    @staticmethod
    def _record_event(
        db: sqlite3.Connection, task_id: str, event_type: str,
        actor: str, details: dict[str, Any] | None = None,
    ) -> None:
        db.execute(
            """INSERT INTO task_events
               (task_id, event_type, actor, created_at, details)
               VALUES (?, ?, ?, ?, ?)""",
            (task_id, event_type, actor, time.time(),
             json.dumps(details or {}, sort_keys=True)),
        )

    def enqueue(
        self, title: str, payload: dict[str, Any] | None = None,
        dedupe_key: str | None = None,
    ) -> str:
        title = title.strip()
        if not title:
            raise QueueError("Task title must not be empty")
        if payload is not None and not isinstance(payload, dict):
            raise QueueError("Task payload must be a JSON object")
        if dedupe_key is not None and (not dedupe_key.strip() or len(dedupe_key) > 200):
            raise QueueError("Dedupe key must contain 1–200 characters")
        now = time.time()
        task_id = uuid.uuid4().hex
        encoded = json.dumps(payload or {}, sort_keys=True)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if dedupe_key is not None:
                existing = db.execute(
                    "SELECT id FROM tasks WHERE dedupe_key=?", (dedupe_key,)
                ).fetchone()
                if existing is not None:
                    db.commit()
                    return existing["id"]
            db.execute(
                """INSERT INTO tasks
                   (id, dedupe_key, title, payload, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'queued', ?, ?)""",
                (task_id, dedupe_key, title, encoded, now, now),
            )
            self._record_event(db, task_id, "queued", "system", {"title": title})
            db.commit()
        return task_id

    def claim(self, worker: str, lease_seconds: int = 120) -> dict[str, Any] | None:
        worker = worker.strip()
        if not worker:
            raise QueueError("Worker name must not be empty")
        if not 1 <= lease_seconds <= 86400:
            raise QueueError("Lease must be between 1 and 86400 seconds")
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # Record expiry before returning abandoned tasks to the queue.
            expired = db.execute(
                """SELECT id, lease_owner, attempts FROM tasks
                   WHERE status='leased' AND lease_until <= ?""",
                (now,),
            ).fetchall()
            for item in expired:
                self._record_event(
                    db, item["id"], "lease_expired", "system",
                    {"previous_worker": item["lease_owner"], "attempts": item["attempts"]},
                )
            db.execute(
                """UPDATE tasks SET status='queued', lease_owner=NULL,
                   lease_until=NULL, updated_at=?
                   WHERE status='leased' AND lease_until <= ?""",
                (now, now),
            )
            row = db.execute(
                """SELECT * FROM tasks WHERE status='queued'
                   ORDER BY created_at, id LIMIT 1"""
            ).fetchone()
            if row is None:
                db.commit()
                return None
            until = now + lease_seconds
            db.execute(
                """UPDATE tasks SET status='leased', lease_owner=?,
                   lease_until=?, attempts=attempts+1, updated_at=?
                   WHERE id=? AND status='queued'""",
                (worker, until, now, row["id"]),
            )
            claimed = db.execute(
                "SELECT * FROM tasks WHERE id=?", (row["id"],)
            ).fetchone()
            self._record_event(
                db, row["id"], "leased", worker,
                {"lease_until": until, "attempt": claimed["attempts"]},
            )
            db.commit()
            return self._decode(claimed)

    def renew(self, task_id: str, worker: str, lease_seconds: int = 120) -> float:
        """Extend a live lease; an expired or reassigned lease cannot be revived."""
        worker = worker.strip()
        if not worker:
            raise QueueError("Worker name must not be empty")
        if not 1 <= lease_seconds <= 86400:
            raise QueueError("Lease must be between 1 and 86400 seconds")
        now = time.time()
        until = now + lease_seconds
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute(
                """UPDATE tasks SET lease_until=?, updated_at=?
                   WHERE id=? AND status='leased' AND lease_owner=?
                   AND lease_until > ?""",
                (until, now, task_id, worker, now),
            ).rowcount
            if changed != 1:
                db.rollback()
                raise QueueError("Cannot renew an expired or unowned lease")
            self._record_event(
                db, task_id, "lease_renewed", worker, {"lease_until": until}
            )
            db.commit()
        return until

    def assert_lease(self, task_id: str, worker: str) -> None:
        """Raise unless this worker still owns a live lease for the task."""
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
        self._check_lease(row, worker)

    def finish(
        self, task_id: str, worker: str, result: dict[str, Any] | None = None
    ) -> None:
        self._settle(task_id, worker, "completed", result=result or {})

    def finish_with_action(
        self, task_id: str, worker: str, action: Callable[[], dict[str, Any]]
    ) -> dict[str, Any]:
        """Run a bounded local action and complete the task under one write lock.

        The SQLite write transaction arbitrates completion against cancellation
        and lease reclamation. If cancellation wins first, the action is never
        called. If this method wins, cancellation waits until the action and
        completion commit together, then observes a terminal task.
        The action must be local, bounded, and must not call back into this queue.
        """
        if not callable(action):
            raise QueueError("Completion action must be callable")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row = db.execute(
                    "SELECT * FROM tasks WHERE id=?", (task_id,)
                ).fetchone()
                self._check_lease(row, worker)
                result = action()
                if not isinstance(result, dict):
                    raise QueueError("Completion action must return a result object")
                encoded = json.dumps(result, sort_keys=True)
                db.execute(
                    """UPDATE tasks SET status='completed', result=?, lease_owner=NULL,
                       lease_until=NULL, updated_at=? WHERE id=?""",
                    (encoded, time.time(), task_id),
                )
                self._record_event(
                    db, task_id, "completed", worker,
                    {"result_keys": sorted(result)},
                )
                db.commit()
                return result
            except BaseException:
                db.rollback()
                raise

    def cancel(self, task_id: str, actor: str, reason: str) -> None:
        """Cancel queued or leased work and revoke any active worker lease."""
        actor = actor.strip()
        reason = reason.strip()
        if not actor:
            raise QueueError("Cancellation actor must not be empty")
        if not reason:
            raise QueueError("Cancellation reason must not be empty")
        if len(reason) > 2000:
            raise QueueError("Cancellation reason must be at most 2000 characters")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            if row is None:
                db.rollback()
                raise QueueError("Task not found")
            if row["status"] not in ("queued", "leased"):
                db.rollback()
                raise QueueError("Only queued or leased tasks can be cancelled")
            db.execute(
                """UPDATE tasks SET status='cancelled', lease_owner=NULL,
                   lease_until=NULL, error=?, updated_at=? WHERE id=?""",
                (reason, time.time(), task_id),
            )
            self._record_event(
                db, task_id, "cancelled", actor, {"reason": reason}
            )
            db.commit()

    def fail(
        self, task_id: str, worker: str, error: str, retry: bool = True,
        max_attempts: int = 3,
    ) -> None:
        if not error.strip():
            raise QueueError("Failure reason must not be empty")
        if max_attempts < 1:
            raise QueueError("max_attempts must be at least 1")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT * FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
            self._check_lease(row, worker)
            next_status = "queued" if retry and row["attempts"] < max_attempts else "failed"
            db.execute(
                """UPDATE tasks SET status=?, lease_owner=NULL, lease_until=NULL,
                   error=?, updated_at=? WHERE id=?""",
                (next_status, error, time.time(), task_id),
            )
            self._record_event(
                db, task_id, "retry_queued" if next_status == "queued" else "failed",
                worker, {"error": error[:500], "attempts": row["attempts"]},
            )
            db.commit()

    def _settle(
        self, task_id: str, worker: str, status: str, result: dict[str, Any]
    ) -> None:
        encoded = json.dumps(result, sort_keys=True)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            self._check_lease(row, worker)
            db.execute(
                """UPDATE tasks SET status=?, result=?, lease_owner=NULL,
                   lease_until=NULL, updated_at=? WHERE id=?""",
                (status, encoded, time.time(), task_id),
            )
            self._record_event(
                db, task_id, status, worker, {"result_keys": sorted(result)}
            )
            db.commit()

    @staticmethod
    def _check_lease(row: sqlite3.Row | None, worker: str) -> None:
        if row is None:
            raise QueueError("Task not found")
        if row["status"] != "leased" or row["lease_owner"] != worker:
            raise QueueError("Task is not leased by this worker")
        if row["lease_until"] is None or row["lease_until"] <= time.time():
            raise QueueError("Task lease has expired")

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["payload"] = json.loads(item["payload"])
        if item["result"] is not None:
            item["result"] = json.loads(item["result"])
        return item

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        """Return one task, including its result or latest error, if it exists."""
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
        return self._decode(row) if row is not None else None

    def health_snapshot(self, now: float | None = None) -> dict[str, Any]:
        """Return a read-only operational snapshot without exposing task payloads."""
        checked_at = time.time() if now is None else float(now)
        with self._connect() as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            rows = db.execute(
                "SELECT status, COUNT(*) AS count FROM tasks GROUP BY status"
            ).fetchall()
            oldest = db.execute(
                "SELECT MIN(created_at) FROM tasks WHERE status='queued'"
            ).fetchone()[0]
            expired = db.execute(
                """SELECT COUNT(*) FROM tasks
                   WHERE status='leased' AND (lease_until IS NULL OR lease_until <= ?)""",
                (checked_at,),
            ).fetchone()[0]
            event_count = db.execute("SELECT COUNT(*) FROM task_events").fetchone()[0]
        counts = {status: 0 for status in
                  ("queued", "leased", "completed", "failed", "cancelled")}
        counts.update({row["status"]: row["count"] for row in rows})
        return {
            "integrity": integrity,
            "task_counts": counts,
            "expired_lease_count": expired,
            "oldest_queued_age_seconds": (
                max(0.0, checked_at - oldest) if oldest is not None else None
            ),
            "event_count": event_count,
            "checked_at": checked_at,
        }

    def list_tasks(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM tasks ORDER BY created_at, id"
            ).fetchall()
        return [self._decode(row) for row in rows]

    def list_events(self, task_id: str | None = None) -> list[dict[str, Any]]:
        """Return append-only task lifecycle events in creation order."""
        with self._connect() as db:
            if task_id is None:
                rows = db.execute(
                    "SELECT * FROM task_events ORDER BY id"
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM task_events WHERE task_id=? ORDER BY id",
                    (task_id,),
                ).fetchall()
        events = [dict(row) for row in rows]
        for event in events:
            event["details"] = json.loads(event["details"])
        return events


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="enqueue a task")
    add.add_argument("title")
    add.add_argument("--payload", default="{}", help="JSON object")
    claim = commands.add_parser("claim", help="claim the oldest queued task")
    claim.add_argument("worker")
    claim.add_argument("--lease-seconds", type=int, default=120)
    done = commands.add_parser("finish", help="complete a leased task")
    done.add_argument("task_id")
    done.add_argument("worker")
    done.add_argument("--result", default="{}", help="JSON object")
    cancel = commands.add_parser("cancel", help="cancel queued or leased work")
    cancel.add_argument("task_id")
    cancel.add_argument("actor")
    cancel.add_argument("--reason", required=True)
    commands.add_parser("list", help="list task records")
    args = parser.parse_args(argv)
    queue = LocalTaskQueue(args.db)
    try:
        if args.command == "add":
            payload = json.loads(args.payload)
            task_id = queue.enqueue(args.title, payload)
            print(json.dumps({"task_id": task_id, "status": "queued"}))
        elif args.command == "claim":
            print(json.dumps(queue.claim(args.worker, args.lease_seconds)))
        elif args.command == "finish":
            queue.finish(args.task_id, args.worker, json.loads(args.result))
            print(json.dumps({"task_id": args.task_id, "status": "completed"}))
        elif args.command == "cancel":
            queue.cancel(args.task_id, args.actor, args.reason)
            print(json.dumps({"task_id": args.task_id, "status": "cancelled"}))
        else:
            print(json.dumps(queue.list_tasks(), indent=2))
    except (QueueError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
