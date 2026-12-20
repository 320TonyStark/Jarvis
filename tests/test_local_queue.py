import tempfile
import unittest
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

    def test_only_one_worker_claims_a_task(self):
        self.queue.enqueue("Single task")
        self.assertIsNotNone(self.queue.claim("worker-1"))
        self.assertIsNone(self.queue.claim("worker-2"))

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

    def test_failure_retries_then_stops(self):
        task_id = self.queue.enqueue("Retry policy")
        self.queue.claim("worker-1")
        self.queue.fail(task_id, "worker-1", "temporary", retry=True, max_attempts=2)
        self.assertEqual(self.queue.list_tasks()[0]["status"], "queued")
        self.queue.claim("worker-1")
        self.queue.fail(task_id, "worker-1", "still failing", retry=True, max_attempts=2)
        self.assertEqual(self.queue.list_tasks()[0]["status"], "failed")

    def test_rejects_empty_title(self):
        with self.assertRaises(QueueError):
            self.queue.enqueue("  ")


if __name__ == "__main__":
    unittest.main()
