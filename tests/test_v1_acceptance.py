import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestration.local_queue import LocalTaskQueue
from scripts.v1_acceptance import mcp_tool, run_acceptance


class V1AcceptanceTests(unittest.TestCase):
    @patch("scripts.v1_acceptance.run_checks")
    def test_acceptance_stops_when_readiness_fails(self, mocked_checks):
        mocked_checks.return_value = {
            "status": "not_ready",
            "checks": [{"name": "ollama_model", "ok": False}],
        }
        with self.assertRaisesRegex(RuntimeError, "Readiness checks failed"):
            run_acceptance("test-model", "http://127.0.0.1:11434", 10)

    @patch("scripts.v1_acceptance.process_one")
    @patch("scripts.v1_acceptance.OllamaBackend")
    @patch("scripts.v1_acceptance.mcp_tool")
    @patch("scripts.v1_acceptance.run_checks")
    def test_acceptance_runs_mcp_worker_and_retrieval_path(
        self, mocked_checks, mocked_mcp, mocked_backend, mocked_process
    ):
        mocked_checks.return_value = {"status": "ready", "checks": []}
        queues = {}

        def fake_mcp(database, name, arguments):
            key = str(database)
            queue = queues.setdefault(key, LocalTaskQueue(database))
            if name == "submit_task":
                task_id = queue.enqueue(arguments["title"], arguments["payload"])
                return {"task_id": task_id, "status": "queued"}
            if name == "get_task":
                return queue.get_task(arguments["task_id"])
            raise AssertionError("Unexpected MCP tool: " + name)

        def fake_process(queue, backend, worker_id, workspace):
            task = queue.claim(worker_id)
            self.assertIsNotNone(task)
            artifact = Path(workspace) / "qa" / "V1_SMOKE_TEST.md"
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_text("# V1 smoke test\n", encoding="utf-8")
            queue.finish(task["id"], worker_id, {
                "backend": "OllamaBackend",
                "model": "test-model",
                "artifact_paths": ["V1_SMOKE_TEST.md"],
            })
            return True

        mocked_mcp.side_effect = fake_mcp
        mocked_process.side_effect = fake_process
        report = run_acceptance("test-model", "http://127.0.0.1:11434", 10)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["mcp_transport"], "stdio")
        self.assertEqual(report["worker_backend"], "OllamaBackend")
        self.assertEqual(report["artifact"], "qa/V1_SMOKE_TEST.md")


    @patch("scripts.v1_acceptance.subprocess.run")
    def test_mcp_tool_accepts_initialize_list_and_call_responses(self, mocked_run):
        payload = {"task_id": "test-task", "status": "queued"}
        responses = [
            {"jsonrpc": "2.0", "id": 1, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {"listChanged": False}},
            }},
            {"jsonrpc": "2.0", "id": 2, "result": {"tools": [
                {"name": "submit_task"},
            ]}},
            {"jsonrpc": "2.0", "id": 3, "result": {"content": [{
                "type": "text", "text": json.dumps(payload),
            }]}},
        ]
        mocked_run.return_value = subprocess.CompletedProcess(
            args=["python", "-m", "orchestration.mcp_server"],
            returncode=0,
            stdout="".join(json.dumps(item) + "\\n" for item in responses),
            stderr="",
        )
        with tempfile.TemporaryDirectory() as temporary:
            result = mcp_tool(Path(temporary) / "queue.sqlite3", "submit_task", {
                "title": "Test task",
            })
        self.assertEqual(result, payload)


if __name__ == "__main__":
    unittest.main()
