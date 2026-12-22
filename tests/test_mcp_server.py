import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestration.ai_worker import process_one
from orchestration.local_queue import LocalTaskQueue, QueueError
from orchestration.mcp_server import JarvisMCPServer, serve


class MCPServerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        subprocess.run(["git", "-C", str(self.root), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(self.root), "config", "user.email", "tests@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(self.root), "config", "user.name", "Jarvis Tests"], check=True)
        (self.root / "README.md").write_text("test repository\\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", "README.md"], check=True)
        subprocess.run(["git", "-C", str(self.root), "commit", "-qm", "initial"], check=True)
        self.queue = LocalTaskQueue(self.root / "tasks.sqlite3")
        self.server = JarvisMCPServer(self.queue, repo_root=self.root)

    def tearDown(self):
        self.temp_dir.cleanup()

    def request(self, method, params=None, request_id=1):
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        return self.server.handle(message)

    def tool(self, name, arguments=None):
        response = self.request("tools/call", {"name": name, "arguments": arguments or {}})
        self.assertNotIn("error", response)
        return response["result"]

    def text_result(self, result):
        return json.loads(result["content"][0]["text"])

    def test_initialize_advertises_tools_capability(self):
        result = self.request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1"},
        })["result"]
        self.assertEqual(result["protocolVersion"], "2024-11-05")
        self.assertIn("tools", result["capabilities"])
        self.assertEqual(result["serverInfo"]["name"], "jarvis-task-queue")
        self.assertIn("isolated multi-agent workspace", result["instructions"])

    def test_initialize_rejects_non_object_params(self):
        response = self.request("initialize", ["invalid"])
        self.assertEqual(response["error"]["code"], -32602)

    def test_tools_list_rejects_non_object_params(self):
        response = self.request("tools/list", "invalid")
        self.assertEqual(response["error"]["code"], -32602)

    def test_tools_list_exposes_expected_tools(self):
        tools = self.request("tools/list")["result"]["tools"]
        self.assertEqual(
            [tool["name"] for tool in tools],
            ["submit_task", "list_tasks", "get_task", "list_agent_workspaces", "create_agent_workspace", "validate_agent_workspace", "list_agent_workspace_files", "read_agent_workspace_file", "write_agent_workspace_files", "get_agent_workspace_diff", "release_agent_workspace", "cancel_task"],
        )



    def test_mcp_workspace_board_lists_assignments_without_file_contents(self):
        self.tool("create_agent_workspace", {
            "agent_id": "claude", "task_id": "feature-001",
            "owned_paths": ["game/feature"],
        })
        result = self.text_result(self.tool("list_agent_workspaces", {"status": "active"}))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["task_id"], "feature-001")
        self.assertEqual(result[0]["agent_id"], "claude")
        self.assertEqual(result[0]["owned_paths"], ["game/feature"])
        self.assertNotIn("content", result[0])

    def test_mcp_agent_workspace_tools_enforce_scope_and_release(self):
        created = self.text_result(self.tool("create_agent_workspace", {
            "agent_id": "claude",
            "task_id": "vehicle-001",
            "owned_paths": ["game/vehicles"],
        }))
        self.assertEqual(created["branch"], "agents/claude/vehicle-001")
        worktree = Path(created["worktree"])
        (worktree / "game/vehicles").mkdir(parents=True)
        (worktree / "game/vehicles/vehicle.py").write_text("vehicle = True\\n")
        (worktree / "tests").mkdir()
        (worktree / "tests/test_escape.py").write_text("assert True\\n")
        report = self.text_result(self.tool("validate_agent_workspace", {
            "task_id": "vehicle-001",
        }))
        self.assertFalse(report["valid"])
        self.assertEqual(report["unauthorized_files"], ["tests/test_escape.py"])
        released = self.text_result(self.tool("release_agent_workspace", {
            "task_id": "vehicle-001",
        }))
        self.assertEqual(released["status"], "released")
        self.assertTrue(worktree.is_dir())

    def test_mcp_agent_workspace_tool_rejects_overlapping_scope(self):
        self.tool("create_agent_workspace", {
            "agent_id": "claude", "task_id": "vehicle-001",
            "owned_paths": ["game/vehicles"],
        })
        result = self.tool("create_agent_workspace", {
            "agent_id": "chatgpt", "task_id": "review-001",
            "owned_paths": ["game"],
        })
        self.assertTrue(result["isError"])
        self.assertIn("File ownership conflict", result["content"][0]["text"])


    def test_mcp_agent_can_list_only_files_in_reserved_paths(self):
        created = self.text_result(self.tool("create_agent_workspace", {
            "agent_id": "claude", "task_id": "listing-001",
            "owned_paths": ["game/feature"],
        }))
        worktree = Path(created["worktree"])
        (worktree / "game/feature").mkdir(parents=True)
        (worktree / "game/feature/main.py").write_text("value = 1\\n")
        (worktree / "tests").mkdir()
        (worktree / "tests/hidden.py").write_text("secret = True\\n")
        result = self.text_result(self.tool("list_agent_workspace_files", {
            "task_id": "listing-001",
        }))
        self.assertEqual(result["files"], ["game/feature/main.py"])
        self.assertFalse(result["truncated"])

    def test_mcp_agent_can_read_write_and_review_scoped_code(self):
        created = self.text_result(self.tool("create_agent_workspace", {
            "agent_id": "claude", "task_id": "feature-001",
            "owned_paths": ["game/feature"],
        }))
        written = self.text_result(self.tool("write_agent_workspace_files", {
            "task_id": "feature-001",
            "files": [{"path": "game/feature/main.py", "content": "value = 42\\n"}],
        }))
        self.assertEqual(written["status"], "written_uncommitted")
        read = self.text_result(self.tool("read_agent_workspace_file", {
            "task_id": "feature-001", "path": "game/feature/main.py",
        }))
        self.assertEqual(read["content"], "value = 42\\n")
        diff = self.text_result(self.tool("get_agent_workspace_diff", {
            "task_id": "feature-001",
        }))
        self.assertTrue(diff["validation"]["valid"])
        self.assertIn("game/feature/main.py", diff["validation"]["changed_files"])
        self.assertIn("value = 42", diff["patch"])

    def test_mcp_agent_file_write_refuses_unowned_paths(self):
        self.tool("create_agent_workspace", {
            "agent_id": "claude", "task_id": "feature-001",
            "owned_paths": ["game/feature"],
        })
        result = self.tool("write_agent_workspace_files", {
            "task_id": "feature-001",
            "files": [{"path": "tests/test_escape.py", "content": "assert True"}],
        })
        self.assertTrue(result["isError"])
        self.assertIn("outside this agent", result["content"][0]["text"])

    def test_tools_call_rejects_falsey_non_object_arguments(self):
        for invalid in ([], "", 0, False, None):
            with self.subTest(arguments=invalid):
                response = self.request("tools/call", {
                    "name": "list_tasks", "arguments": invalid,
                })
                self.assertTrue(response["result"]["isError"])
                self.assertIn("Tool arguments must be a JSON object",
                              response["result"]["content"][0]["text"])

    def test_tools_call_requires_a_non_empty_tool_name(self):
        for invalid in (None, "", [], 0):
            with self.subTest(name=invalid):
                response = self.request("tools/call", {"name": invalid})
                self.assertEqual(response["error"]["code"], -32602)

    def test_submit_task_queues_into_shared_database(self):
        result = self.text_result(self.tool("submit_task", {
            "title": "Build a prototype",
            "payload": {"studio": "art"},
            "dedupe_key": "round-1:art",
        }))
        task = self.queue.get_task(result["task_id"])
        self.assertEqual(result["status"], "queued")
        self.assertEqual(task["payload"], {"studio": "art"})
        self.assertEqual(task["status"], "queued")

    def test_submit_task_deduplication_uses_queue_contract(self):
        args = {"title": "First", "dedupe_key": "same-key"}
        first = self.text_result(self.tool("submit_task", args))
        second = self.text_result(self.tool("submit_task", {"title": "Second", "dedupe_key": "same-key"}))
        self.assertEqual(first["task_id"], second["task_id"])

    def test_list_tasks_returns_bounded_latest_tasks(self):
        ids = [self.queue.enqueue(f"Task {index}") for index in range(3)]
        tasks = self.text_result(self.tool("list_tasks"))
        self.assertEqual([task["id"] for task in tasks], list(reversed(ids)))

    def test_mcp_submit_worker_process_get_task_end_to_end(self):
        submitted = self.text_result(self.tool("submit_task", {
            "title": "Create a smoke-test artifact",
            "payload": {"team_id": "art"},
        }))
        task_id = submitted["task_id"]

        class FakeBackend:
            model = "fake-mcp-integration"

            def generate(self, prompt):
                return json.dumps({
                    "summary": "Created a verified MCP-to-worker smoke-test artifact.",
                    "files": [{"path": "index.html", "content": "<h1>Jarvis MCP</h1>"}],
                })

        workspace = self.root / "workspace"
        self.assertTrue(process_one(
            self.queue, FakeBackend(), "mcp-integration-worker",
            workspace=workspace,
        ))
        retrieved = self.text_result(self.tool("get_task", {"task_id": task_id}))
        self.assertEqual(retrieved["status"], "completed")
        self.assertEqual(retrieved["result"]["worker_id"], "mcp-integration-worker")
        self.assertIn("index.html", retrieved["result"]["artifact_paths"])
        self.assertEqual(
            (workspace / "art" / "index.html").read_text(encoding="utf-8"),
            "<h1>Jarvis MCP</h1>",
        )

    def test_cancel_task_revokes_queued_task_through_mcp(self):
        submitted = self.text_result(self.tool("submit_task", {"title": "Cancel through MCP"}))
        task_id = submitted["task_id"]
        cancelled = self.text_result(self.tool("cancel_task", {
            "task_id": task_id, "reason": "No longer needed",
        }))
        self.assertEqual(cancelled, {"task_id": task_id, "status": "cancelled"})
        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "cancelled")
        self.assertEqual(self.queue.list_events(task_id)[-1]["event_type"], "cancelled")
        self.assertIsNone(self.queue.claim("worker-after-cancel"))

    def test_cancel_task_revokes_leased_task_and_rejects_terminal_tasks(self):
        task_id = self.queue.enqueue("Cancel active task")
        self.queue.claim("worker-active")
        result = self.text_result(self.tool("cancel_task", {
            "task_id": task_id, "reason": "Stop active work",
        }))
        self.assertEqual(result["status"], "cancelled")
        with self.assertRaisesRegex(QueueError, "Only queued or leased"):
            self.queue.cancel(task_id, "operator", "Too late")

    def test_cancel_task_validates_arguments(self):
        for arguments in (
            {"task_id": "x"},
            {"task_id": "x", "reason": " "},
            {"task_id": "x", "reason": "too long" * 300},
            {"task_id": "x", "reason": "valid", "extra": True},
        ):
            with self.subTest(arguments=arguments):
                result = self.tool("cancel_task", arguments)
                self.assertTrue(result["isError"])

    def test_get_task_unknown_id_returns_tool_error(self):
        result = self.tool("get_task", {"task_id": "missing"})
        self.assertTrue(result["isError"])
        self.assertIn("Task not found", result["content"][0]["text"])

    def test_invalid_payload_is_rejected(self):
        result = self.tool("submit_task", {"title": "Bad payload", "payload": []})
        self.assertTrue(result["isError"])

    def test_oversized_payload_is_rejected(self):
        result = self.tool("submit_task", {"title": "Too large", "payload": {"data": "x" * 41000}})
        self.assertTrue(result["isError"])

    def test_notifications_have_no_response(self):
        self.assertIsNone(self.server.handle({
            "jsonrpc": "2.0", "method": "notifications/initialized"
        }))
        self.assertTrue(self.server.initialized)


    def test_stdio_rejects_non_finite_json_numbers_without_queueing_tasks(self):
        incoming = "\n".join([
            '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"submit_task","arguments":{"title":"NaN payload","payload":{"value":NaN}}}}',
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"submit_task","arguments":{"title":"Overflow payload","payload":{"value":1e999}}}}',
            "",
        ])
        output = io.StringIO()
        self.assertEqual(serve(self.server, io.StringIO(incoming), output), 0)
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(responses), 2)
        self.assertTrue(all(item["error"]["code"] == -32700 for item in responses))
        self.assertEqual(self.queue.list_tasks(), [])

    def test_tool_payload_serializer_rejects_non_finite_numbers(self):
        response = self.request("tools/call", {
            "name": "submit_task",
            "arguments": {"title": "Invalid number", "payload": {"value": float("nan")}},
        })
        self.assertTrue(response["result"]["isError"])
        self.assertIn("Out of range float values", response["result"]["content"][0]["text"])
        self.assertEqual(self.queue.list_tasks(), [])

    def test_stdio_transport_reads_and_writes_json_lines(self):
        incoming = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2024-11-05"}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                        "params": {"name": "submit_task", "arguments": {"title": "stdio"}}}),
            "",
        ])
        output = io.StringIO()
        self.assertEqual(serve(JarvisMCPServer(self.queue), io.StringIO(incoming), output), 0)
        lines = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(lines), 2)
        task_id = json.loads(lines[1]["result"]["content"][0]["text"])["task_id"]
        self.assertEqual(self.queue.get_task(task_id)["status"], "queued")


if __name__ == "__main__":
    unittest.main()
