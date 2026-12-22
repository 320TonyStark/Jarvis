import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from orchestration.local_queue import LocalTaskQueue
from orchestration.mcp_server import JarvisMCPServer, serve, _json_text

class GodotMCPServerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.queue=LocalTaskQueue(self.root/"tasks.sqlite3")
        self.server=JarvisMCPServer(self.queue)

    def tearDown(self):
        self.temp.cleanup()

    def request(self,method,params=None):
        message={"jsonrpc":"2.0","id":1,"method":method}
        if params is not None: message["params"]=params
        return self.server.handle(message)

    def tool(self,name,args=None):
        response=self.request("tools/call",{"name":name,"arguments":{} if args is None else args})
        self.assertNotIn("error",response)
        return response["result"]

    def text_result(self,result):
        return json.loads(result["content"][0]["text"])

    def test_initialize_identifies_godot_bridge(self):
        result=self.request("initialize",{"protocolVersion":"2024-11-05"})["result"]
        self.assertEqual(result["serverInfo"]["name"],"jarvis-godot-bridge")
        self.assertIn("Godot 4.8",result["instructions"])

    def test_tool_catalog_contains_only_godot_engine_operations(self):
        names=[item["name"] for item in self.request("tools/list")["result"]["tools"]]
        self.assertIn("godot_validate",names)
        self.assertIn("godot_get_preview",names)
        for name in ("godot_launch","godot_status","godot_stop","godot_capture_window","godot_read_runtime_log"):
            self.assertIn(name,names)
        self.assertFalse(any("unreal" in name.lower() for name in names))
        self.assertFalse(any(name in names for name in ("build_unreal_editor","inspect_unreal_editor")))

    def test_godot_pipeline_command_is_fixed_and_allowlisted(self):
        self.server.pipeline=self.root/"game_pipeline.py"
        self.server.pipeline.write_text("# stub",encoding="utf-8")
        with patch("orchestration.mcp_server.subprocess.run",
                   return_value=SimpleNamespace(returncode=0,stdout="Godot validation passed")) as mocked:
            result=self.text_result(self.tool("godot_validate"))
        self.assertTrue(result["success"])
        self.assertEqual(mocked.call_args.args[0][-1],"validate")
        self.assertEqual(mocked.call_args.kwargs["timeout"],900)

    def test_desktop_tools_reject_caller_supplied_arguments(self):
        for name in ("godot_launch","godot_status","godot_stop","godot_capture_window","godot_read_runtime_log"):
            result=self.tool(name,{"command":"anything"})
            self.assertTrue(result["isError"])

    def test_engine_tools_reject_caller_supplied_arguments(self):
        result=self.tool("godot_validate",{"command":"anything"})
        self.assertTrue(result["isError"])

    def test_pipeline_timeout_becomes_tool_error(self):
        import subprocess
        self.server.pipeline=self.root/"game_pipeline.py"
        self.server.pipeline.write_text("# stub",encoding="utf-8")
        with patch("orchestration.mcp_server.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("godot",900)):
            result=self.tool("godot_validate")
        self.assertTrue(result["isError"])
        self.assertIn("timed out",result["content"][0]["text"])

    def test_task_queue_round_trip(self):
        created=self.text_result(self.tool("submit_task",{"title":"Build a scene","payload":{"team":"art"}}))
        task=self.queue.get_task(created["task_id"])
        self.assertEqual(created["status"],"queued")
        self.assertEqual(task["payload"],{"team":"art"})
        listed=self.text_result(self.tool("list_tasks"))
        self.assertEqual(listed[0]["id"],created["task_id"])

    def test_task_deduplication(self):
        first=self.text_result(self.tool("submit_task",{"title":"one","dedupe_key":"same"}))
        second=self.text_result(self.tool("submit_task",{"title":"two","dedupe_key":"same"}))
        self.assertEqual(first["task_id"],second["task_id"])

    def test_cancel_task(self):
        created=self.text_result(self.tool("submit_task",{"title":"cancel me"}))
        result=self.text_result(self.tool("cancel_task",{"task_id":created["task_id"],"reason":"stop"}))
        self.assertEqual(result["status"],"cancelled")

    def test_invalid_arguments_are_rejected(self):
        for invalid in ([], "", 0, False, None):
            response=self.request("tools/call",{"name":"list_tasks","arguments":invalid})
            self.assertTrue(response["result"]["isError"])

    def test_unknown_unreal_tool_is_not_supported(self):
        result=self.tool("build_unreal_editor")
        self.assertTrue(result["isError"])
        self.assertIn("Unknown tool",result["content"][0]["text"])

    def test_preview_image_is_confined_to_godot_artifacts(self):
        base=self.root/"game"/"Godot"/"artifacts"
        base.mkdir(parents=True)
        (base/"Jarvis_City_Preview.png").write_bytes(b"png")
        self.server.project_root=self.root
        with patch("orchestration.mcp_server.base64.b64encode",return_value=b"cG5n"):
            result=self.tool("godot_get_preview")
        self.assertEqual(result["content"][0]["type"],"image")
        self.assertEqual(result["content"][0]["data"],"cG5n")

    def test_stdio_json_lines(self):
        incoming=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}})+"\n"
        incoming+=json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})+"\n"
        output=io.StringIO()
        self.assertEqual(serve(self.server,io.StringIO(incoming),output),0)
        self.assertEqual(len(output.getvalue().splitlines()),2)

    def test_notifications_do_not_emit_responses(self):
        self.assertIsNone(self.server.handle({"jsonrpc":"2.0","method":"notifications/initialized"}))
        self.assertTrue(self.server.initialized)

if __name__=="__main__":
    unittest.main()
