import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue, QueueError


class LocalTaskQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "queue.sqlite3"
        self.queue = LocalTaskQueue(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_enqueue_claim_and_finish_persists(self):
        task_id = self.queue.enqueue("Build a smoke-test task", {"team": "pilot"})
        claimed = self.queue.claim("worker-1")
        self.assertEqual(claimed["id"], task_id)
        self.assertEqual(claimed["payload"], {"team": "pilot"})
        self.assertEqual(claimed["status"], "leased")

        # Reopening the queue uses the same durable database.
        reopened = LocalTaskQueue(self.db_path)
        reopened.finish(task_id, "worker-1", {"note": "completed"})
        task = reopened.list_tasks()[0]
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["result"], {"note": "completed"})

    def test_enqueue_dedupe_key_is_idempotent(self):
        first = self.queue.enqueue(
            "Studio contender", {"studio": "art"}, dedupe_key="round-1:art"
        )
        second = self.queue.enqueue(
            "Duplicate contender", {"studio": "art"}, dedupe_key="round-1:art"
        )
        self.assertEqual(first, second)
        self.assertEqual(len(self.queue.list_tasks()), 1)

    def test_only_one_worker_claims_a_task(self):
        self.queue.enqueue("Single task")
        self.assertIsNotNone(self.queue.claim("worker-1"))
        self.assertIsNone(self.queue.claim("worker-2"))

    def test_concurrent_workers_cannot_claim_same_task(self):
        task_id = self.queue.enqueue("One task, many claimers")
        worker_names = [f"worker-{index}" for index in range(12)]
        with ThreadPoolExecutor(max_workers=len(worker_names)) as pool:
            claims = list(pool.map(self.queue.claim, worker_names))
        winners = [claim for claim in claims if claim is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(winners[0]["id"], task_id)

    def test_wrong_worker_cannot_finish_task(self):
        task_id = self.queue.enqueue("Owned task")
        self.queue.claim("worker-1")
        with self.assertRaises(QueueError):
            self.queue.finish(task_id, "worker-2")

    def test_expired_lease_is_requeued(self):
        task_id = self.queue.enqueue("Lease recovery")
        self.queue.claim("worker-1", lease_seconds=1)
        with self.queue._connect() as db:
            db.execute(
                "UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,)
            )
        claimed = self.queue.claim("worker-2")
        self.assertEqual(claimed["id"], task_id)
        self.assertEqual(claimed["attempts"], 2)
        self.assertEqual(claimed["lease_owner"], "worker-2")

    def test_live_lease_can_be_renewed(self):
        task_id = self.queue.enqueue("Long-running task")
        self.queue.claim("worker-1", lease_seconds=2)
        renewed_until = self.queue.renew(task_id, "worker-1", lease_seconds=30)
        task = self.queue.list_tasks()[0]
        self.assertGreater(renewed_until, task["created_at"])
        self.assertGreater(task["lease_until"], 0)

    def test_expired_lease_cannot_be_renewed_by_old_worker(self):
        task_id = self.queue.enqueue("Expired task")
        self.queue.claim("worker-1", lease_seconds=2)
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))
        with self.assertRaises(QueueError):
            self.queue.renew(task_id, "worker-1", lease_seconds=30)

    def test_other_worker_cannot_renew_lease(self):
        task_id = self.queue.enqueue("Owned task")
        self.queue.claim("worker-1")
        with self.assertRaises(QueueError):
            self.queue.renew(task_id, "worker-2")

    def test_failure_retries_then_stops(self):
        task_id = self.queue.enqueue("Retry policy")
        self.queue.claim("worker-1")
        self.queue.fail(task_id, "worker-1", "temporary", retry=True, max_attempts=2)
        self.assertEqual(self.queue.list_tasks()[0]["status"], "queued")
        self.queue.claim("worker-1")
        self.queue.fail(task_id, "worker-1", "still failing", retry=True, max_attempts=2)
        self.assertEqual(self.queue.list_tasks()[0]["status"], "failed")


    def test_expired_lease_cannot_finish_before_reclaim(self):
        task_id = self.queue.enqueue("Stale completion")
        self.queue.claim("worker-1", lease_seconds=30)
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))
        with self.assertRaisesRegex(QueueError, "expired"):
            self.queue.finish(task_id, "worker-1", {"late": True})

    def test_expired_lease_cannot_fail_before_reclaim(self):
        task_id = self.queue.enqueue("Stale failure")
        self.queue.claim("worker-1", lease_seconds=30)
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))
        with self.assertRaisesRegex(QueueError, "expired"):
            self.queue.fail(task_id, "worker-1", "late failure")


    def test_task_lifecycle_events_are_append_only_and_ordered(self):
        task_id = self.queue.enqueue("Audited task")
        self.queue.claim("worker-1")
        self.queue.renew(task_id, "worker-1", lease_seconds=30)
        self.queue.finish(task_id, "worker-1", {"verified": True})

        events = self.queue.list_events(task_id)
        self.assertEqual(
            [event["event_type"] for event in events],
            ["queued", "leased", "lease_renewed", "completed"],
        )
        self.assertEqual(events[1]["actor"], "worker-1")
        self.assertEqual(events[-1]["details"], {"result_keys": ["verified"]})

    def test_expired_lease_recovery_is_recorded_in_audit_history(self):
        task_id = self.queue.enqueue("Audited recovery")
        self.queue.claim("worker-1", lease_seconds=30)
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))

        self.queue.claim("worker-2", lease_seconds=30)
        events = self.queue.list_events(task_id)
        expiry = next(event for event in events if event["event_type"] == "lease_expired")
        self.assertEqual(expiry["actor"], "system")
        self.assertEqual(expiry["details"]["previous_worker"], "worker-1")
        self.assertEqual(events[-1]["event_type"], "leased")
        self.assertEqual(events[-1]["actor"], "worker-2")


    def test_cancel_queued_task_prevents_future_claims(self):
        task_id = self.queue.enqueue("Cancel before work")
        self.queue.cancel(task_id, "operator", "No longer needed")
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "cancelled")
        self.assertIsNone(self.queue.claim("worker-1"))
        event = self.queue.list_events(task_id)[-1]
        self.assertEqual(event["event_type"], "cancelled")
        self.assertEqual(event["actor"], "operator")

    def test_cancel_leased_task_revokes_worker_ownership(self):
        task_id = self.queue.enqueue("Cancel active work")
        self.queue.claim("worker-1")
        self.queue.cancel(task_id, "operator", "Stop this task")
        self.assertEqual(self.queue.list_tasks()[0]["status"], "cancelled")
        with self.assertRaises(QueueError):
            self.queue.finish(task_id, "worker-1", {"late": True})

    def test_terminal_task_cannot_be_cancelled(self):
        task_id = self.queue.enqueue("Already completed")
        self.queue.claim("worker-1")
        self.queue.finish(task_id, "worker-1")
        with self.assertRaisesRegex(QueueError, "Only queued or leased"):
            self.queue.cancel(task_id, "operator", "Too late")

    def test_legacy_queue_database_migrates_to_support_cancellation(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.sqlite3"
        connection = sqlite3.connect(legacy_path)
        connection.execute("""
            CREATE TABLE tasks (
                id TEXT PRIMARY KEY,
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
        connection.execute(
            "INSERT INTO tasks VALUES (?, ?, ?, 'queued', 1, 1, NULL, NULL, 0, NULL, NULL)",
            ("legacy-task", "Legacy task", "{}"),
        )
        connection.commit()
        connection.close()

        migrated = LocalTaskQueue(legacy_path)
        migrated.cancel("legacy-task", "migration-test", "Migration succeeded")
        task = next(item for item in migrated.list_tasks() if item["id"] == "legacy-task")
        self.assertEqual(task["status"], "cancelled")
        self.assertEqual(migrated.list_events("legacy-task")[-1]["event_type"], "cancelled")


    def test_get_task_returns_live_status_result_and_error(self):
        task_id = self.queue.enqueue("Look up task", {"source": "mcp"})
        queued = self.queue.get_task(task_id)
        self.assertEqual(queued["status"], "queued")
        self.assertEqual(queued["payload"], {"source": "mcp"})
        self.assertIsNone(queued["result"])

        self.queue.claim("worker-1")
        self.queue.finish(task_id, "worker-1", {"answer": "ready"})
        completed = self.queue.get_task(task_id)
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["result"], {"answer": "ready"})
        self.assertIsNone(completed["error"])

    def test_get_task_returns_none_for_unknown_id(self):
        self.assertIsNone(self.queue.get_task("missing-task"))

    def test_rejects_empty_title(self):
        with self.assertRaises(QueueError):
            self.queue.enqueue("  ")


if __name__ == "__main__":
    unittest.main()
