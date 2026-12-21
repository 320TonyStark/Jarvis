import tempfile
import unittest
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from orchestration.diagnostics import enqueue_diagnostic, normalize_diagnostic


class DiagnosticIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.queue = LocalTaskQueue(Path(self.temp.name) / "queue.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_queues_runtime_and_qa_reviews_with_bounded_permissions(self):
        result = enqueue_diagnostic(self.queue, {
            "source": "webllm", "message": "Object has already been disposed",
            "stack": "Error: disposed", "url": "https://example.test/?token=secret",
        })
        self.assertEqual(result["status"], "queued")
        tasks = self.queue.list_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual({task["payload"]["studio"] for task in tasks}, {"engineering", "qa"})
        for task in tasks:
            payload = task["payload"]
            self.assertEqual(payload["worker_permissions"], ["artifact_write"])
            self.assertEqual(payload["requested_operations"], ["analyze", "review", "write_test_plan"])
            self.assertNotIn("token=secret", payload["diagnostic_report"]["url"])
            self.assertIn("site/index.html", payload["context_files"])

    def test_deduplicates_identical_diagnostic_reports(self):
        report = {"message": "disposed object", "source": "webllm"}
        first = enqueue_diagnostic(self.queue, report)
        second = enqueue_diagnostic(self.queue, report)
        self.assertEqual([x["task_id"] for x in first["tasks"]],
                         [x["task_id"] for x in second["tasks"]])
        self.assertEqual(len(self.queue.list_tasks()), 2)

    def test_rejects_unknown_fields_and_missing_message(self):
        with self.assertRaisesRegex(ValueError, "unsupported fields"):
            normalize_diagnostic({"message": "oops", "password": "secret"})
        with self.assertRaisesRegex(ValueError, "required"):
            normalize_diagnostic({"source": "webllm"})

    def test_rejects_oversized_stack(self):
        with self.assertRaisesRegex(ValueError, "stack exceeds"):
            normalize_diagnostic({"message": "oops", "stack": "x" * 5001})


if __name__ == "__main__":
    unittest.main()
