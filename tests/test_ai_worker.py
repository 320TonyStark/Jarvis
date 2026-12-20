import json
import tempfile
import unittest
import time
from pathlib import Path
from unittest.mock import patch

from orchestration.ai_worker import OllamaBackend, make_task_input, process_one
from orchestration.local_queue import LocalTaskQueue


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps(self.payload).encode("utf-8")


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.queue = LocalTaskQueue(Path(self.temp_dir.name) / "tasks.sqlite3")
    def tearDown(self): self.temp_dir.cleanup()

    def test_task_prompt_serializes_task_data(self):
        prompt = make_task_input({"id":"abc","title":"Review prototype","payload":{"team":"QA"}})
        self.assertIn('"team": "QA"', prompt)
        self.assertIn("Review prototype", prompt)

    @patch("orchestration.ai_worker.urlopen")
    def test_ollama_backend_posts_chat_request(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"message":{"content":"Concrete deliverable"}})
        backend = OllamaBackend("http://localhost:11434/", "test-model", timeout=12)
        self.assertEqual(backend.generate("hello"), "Concrete deliverable")
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:11434/api/chat")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "test-model")
        self.assertFalse(body["stream"])

    def test_process_one_persists_result(self):
        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt): return "Designed a testable prototype."
        self.queue.enqueue("Design prototype", {"studio":"engineering"})
        self.assertTrue(process_one(self.queue, FakeBackend(), "worker-test"))
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["result"]["output"], "Designed a testable prototype.")
        self.assertEqual(task["result"]["backend"], "FakeBackend")

    def test_worker_renews_lease_during_long_inference(self):
        class SlowFakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                time.sleep(1.4)
                return "Finished after a lease heartbeat."
        self.queue.enqueue("Slow but valid task")
        self.assertTrue(process_one(
            self.queue, SlowFakeBackend(), "worker-heartbeat", lease_seconds=3
        ))
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["attempts"], 1)

    def test_empty_queue_does_not_call_backend(self):
        class NeverCalled:
            def generate(self, prompt): raise AssertionError("must not run")
        self.assertFalse(process_one(self.queue, NeverCalled(), "worker-test"))


if __name__ == "__main__":
    unittest.main()
