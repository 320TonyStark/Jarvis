import io
import json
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
        self.queue = LocalTaskQueue(self.root / "tasks.sqlite3")
        self.server = JarvisMCPServer(self.queue)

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
        self.assertEqual(result["serverInfo"]["name"], "jarvis-engine-bridge")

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
            ["submit_task", "list_tasks", "get_task", "engine_doctor",
             "generate_city_assets", "import_city_assets", "build_unreal_editor",
             "inspect_engine_project", "read_city_manifest", "get_city_preview",
             "inspect_unreal_editor", "read_editor_inspection", "get_unreal_preview", "cancel_task"],
        )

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



    def test_engine_pipeline_uses_fixed_allowlisted_command(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        self.server.pipeline = self.root / "game_pipeline.py"
        self.server.pipeline.write_text("# test stub", encoding="utf-8")
        with patch("orchestration.mcp_server.subprocess.run",
                   return_value=SimpleNamespace(returncode=0, stdout="doctor passed")) as run:
            result = self.text_result(self.tool("engine_doctor"))
        self.assertTrue(result["success"])
        self.assertEqual(result["operation"], "doctor")
        self.assertEqual(run.call_args.args[0][-1], "doctor")
        self.assertEqual(run.call_args.kwargs["timeout"], 45)

    def test_engine_tool_rejects_caller_supplied_arguments(self):
        result = self.tool("generate_city_assets", {"command": "arbitrary"})
        self.assertTrue(result["isError"])

    def test_engine_pipeline_timeout_is_reported_as_tool_error(self):
        from unittest.mock import patch
        import subprocess
        self.server.pipeline = self.root / "game_pipeline.py"
        self.server.pipeline.write_text("# test stub", encoding="utf-8")
        with patch("orchestration.mcp_server.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("python", 1200)):
            result = self.tool("generate_city_assets")
        self.assertTrue(result["isError"])
        self.assertIn("timed out", result["content"][0]["text"])

    def test_inspect_engine_project_reads_only_repository_descriptor(self):
        project = self.root / "game" / "Unreal"
        project.mkdir(parents=True)
        (project / "EpicGame.uproject").write_text(json.dumps({
            "EngineAssociation": "5.9",
            "Plugins": [{"Name": "PythonScriptPlugin", "Enabled": True}],
        }), encoding="utf-8")
        self.server.project_root = self.root
        result = self.text_result(self.tool("inspect_engine_project"))
        self.assertTrue(result["project_exists"])
        self.assertEqual(result["engine_association"], "5.9")
        self.assertEqual(result["enabled_plugins"], ["PythonScriptPlugin"])


    def test_get_city_preview_returns_mcp_image_content(self):
        import base64
        from unittest.mock import patch
        export_dir = self.root / "game" / "Unreal" / "Artifacts" / "BlenderExports"
        export_dir.mkdir(parents=True)
        preview = export_dir / "Jarvis_Modular_City_Preview.png"
        preview.write_bytes(b"png-test")
        self.server.project_root = self.root
        with patch("orchestration.mcp_server.base64.b64encode",
                   return_value=b"cG5nLXRlc3Q="):
            result = self.tool("get_city_preview")
        self.assertEqual(result["content"][0]["type"], "image")
        self.assertEqual(result["content"][0]["mimeType"], "image/png")
        self.assertEqual(result["content"][0]["data"], "cG5nLXRlc3Q=")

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
