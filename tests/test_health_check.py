import tempfile
import unittest
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from scripts.health_check import build_report


class QueueHealthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.queue = LocalTaskQueue(Path(self.temp_dir.name) / "queue.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_empty_queue_is_healthy_and_does_not_expose_payloads(self):
        self.queue.enqueue("Private task", {"secret": "not in health report"})
        report = build_report(self.queue)
        self.assertEqual(report["status"], "healthy")
        self.assertEqual(report["task_counts"]["queued"], 1)
        self.assertNotIn("secret", str(report))
        self.assertEqual(report["integrity"], "ok")

    def test_expired_lease_is_reported_as_degraded(self):
        task_id = self.queue.enqueue("Expired lease")
        self.queue.claim("worker", lease_seconds=30)
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))
        report = build_report(self.queue)
        self.assertEqual(report["status"], "degraded")
        self.assertIn("One or more worker leases have expired", report["reasons"])
        self.assertEqual(report["expired_lease_count"], 1)

    def test_failed_task_is_reported_as_degraded(self):
        self.queue.enqueue("Fail this task")
        task = self.queue.claim("worker")
        self.queue.fail(task["id"], "worker", "permanent test failure", retry=False)
        report = build_report(self.queue)
        self.assertEqual(report["status"], "degraded")
        self.assertIn("One or more tasks are in the failed terminal state", report["reasons"])

    def test_old_queued_task_uses_configured_age_threshold(self):
        task_id = self.queue.enqueue("Old task")
        with self.queue._connect() as db:
            db.execute("UPDATE tasks SET created_at=1 WHERE id=?", (task_id,))
        report = build_report(self.queue, max_queue_age_seconds=60)
        self.assertEqual(report["status"], "degraded")
        self.assertIn("The oldest queued task exceeds the configured age limit", report["reasons"])

    def test_invalid_age_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            build_report(self.queue, max_queue_age_seconds=0)


if __name__ == "__main__":
    unittest.main()
