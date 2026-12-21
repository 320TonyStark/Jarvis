"""Worker failure/retry regression tests using no model server or dependencies."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestration.ai_worker import process_one
from orchestration.local_queue import LocalTaskQueue


class TimeoutBackend:
    """Deterministic stand-in for an inference request that times out."""

    model = "timeout-test-model"

    def __init__(self):
        self.calls = 0

    def generate(self, prompt: str) -> str:
        self.calls += 1
        raise TimeoutError("simulated inference timeout")


class WorkerRetryRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.queue = LocalTaskQueue(root / "queue.sqlite3")
        self.workspace = root / "artifacts"
        self.task_id = self.queue.enqueue(
            "Exercise bounded worker retry",
            {"team_id": "qa", "required_deliverables": ["RESULT.md"]},
        )
        self.backend = TimeoutBackend()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_transient_timeout_is_requeued_then_fails_at_attempt_limit(self):
        # First timeout is retryable and returns the task to the queue.
        self.assertTrue(process_one(
            self.queue, self.backend, "retry-worker", workspace=self.workspace
        ))
        first = self.queue.get_task(self.task_id)
        self.assertEqual(first["status"], "queued")
        self.assertEqual(first["attempts"], 1)
        self.assertIn("TimeoutError", first["error"])
        self.assertFalse(self.workspace.exists())

        # The worker's configured two-attempt limit makes the second timeout terminal.
        self.assertTrue(process_one(
            self.queue, self.backend, "retry-worker", workspace=self.workspace
        ))
        second = self.queue.get_task(self.task_id)
        self.assertEqual(second["status"], "failed")
        self.assertEqual(second["attempts"], 2)
        self.assertIn("TimeoutError", second["error"])
        self.assertEqual(self.backend.calls, 2)
        self.assertFalse(self.workspace.exists())

        events = self.queue.list_events(self.task_id)
        event_types = [event["event_type"] for event in events]
        self.assertIn("retry_queued", event_types)
        self.assertEqual(event_types[-1], "failed")

    def test_worker_can_process_new_task_after_previous_timeout(self):
        self.assertTrue(process_one(
            self.queue, self.backend, "retry-worker", workspace=self.workspace
        ))
        # The first task was requeued by its timeout; exhaust its final retry
        # before enqueueing the new task so FIFO claiming tests true recovery.
        self.assertTrue(process_one(
            self.queue, self.backend, "retry-worker", workspace=self.workspace
        ))
        self.assertEqual(self.queue.get_task(self.task_id)["status"], "failed")

        next_task = self.queue.enqueue(
            "Second task after an inference timeout",
            {"team_id": "performance", "required_deliverables": ["RESULT.md"]},
        )

        class SuccessfulBackend:
            model = "fake-success-model"

            def generate(self, prompt: str) -> str:
                return (
                    '{"summary":"Recovered successfully","files":'
                    '[{"path":"RESULT.md","content":"worker recovered"}]}'
                )

        self.assertTrue(process_one(
            self.queue, SuccessfulBackend(), "recovery-worker",
            workspace=self.workspace,
        ))
        self.assertEqual(self.queue.get_task(next_task)["status"], "completed")
        self.assertTrue((self.workspace / "performance" / "RESULT.md").is_file())


if __name__ == "__main__":
    unittest.main()
