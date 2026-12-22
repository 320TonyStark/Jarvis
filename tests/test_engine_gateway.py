import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestration.engine_gateway import EngineGateway, GatewayError


class EngineGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "game" / "Unreal"
        self.artifacts = self.project / "Artifacts"
        self.artifacts.mkdir(parents=True)
        (self.project / "EpicGame.uproject").write_text('{"EngineAssociation":"5.9"}', encoding="utf-8")
        self.gateway = EngineGateway(self.root, token="x" * 40)

    def tearDown(self):
        self.temp.cleanup()

    def test_authentication_uses_constant_time_token_check_contract(self):
        self.assertTrue(self.gateway.authenticate("x" * 40))
        self.assertFalse(self.gateway.authenticate("wrong"))
        self.assertFalse(EngineGateway(self.root, token="").authenticate("anything"))

    def test_origin_policy_requires_explicit_allowlist_for_browser_origins(self):
        self.gateway.allowed_origins = {"https://chatgpt.com"}
        self.assertTrue(self.gateway.origin_allowed(None))
        self.assertTrue(self.gateway.origin_allowed("https://chatgpt.com"))
        self.assertFalse(self.gateway.origin_allowed("https://evil.example"))

    def test_initialize_and_tools_list(self):
        initialized = self.gateway.handle({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05"},
        })
        self.assertEqual(initialized["result"]["serverInfo"]["name"], "jarvis-engine-gateway")
        listed = self.gateway.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [item["name"] for item in listed["result"]["tools"]]
        self.assertEqual(names, [
            "engine_status", "inspect_project", "run_pipeline",
            "list_artifacts", "read_artifact", "render_blender_preview",
        ])

    def test_inspect_project_only_accepts_allowlisted_subpaths(self):
        (self.project / "Config").mkdir()
        (self.project / "Config" / "DefaultEngine.ini").write_text("[/Script/Engine.Engine]", encoding="utf-8")
        result = self.gateway.call("inspect_project", {"subpath": "game/Unreal/Config"})
        parsed = json.loads(result["content"][0]["text"])
        self.assertTrue(any(item["path"].endswith("DefaultEngine.ini") for item in parsed["entries"]))
        with self.assertRaises(GatewayError):
            self.gateway.call("inspect_project", {"subpath": "../../"})

    def test_artifact_reader_returns_image_content_and_text(self):
        image_bytes = b"\x89PNG\r\n\x1a\njarvis"
        (self.artifacts / "preview.png").write_bytes(image_bytes)
        (self.artifacts / "report.json").write_text('{"ok":true}', encoding="utf-8")
        image_result = self.gateway.call("read_artifact", {"path": "preview.png"})
        image_block = image_result["content"][0]
        self.assertEqual(image_block["type"], "image")
        self.assertEqual(base64.b64decode(image_block["data"]), image_bytes)
        text_result = self.gateway.call("read_artifact", {"path": "report.json"})
        self.assertEqual(text_result["content"][0]["text"], '{"ok":true}')

    def test_artifact_reader_rejects_traversal_and_unsupported_binary(self):
        outside = self.root / "secret.txt"
        outside.write_text("secret", encoding="utf-8")
        with self.assertRaises(GatewayError):
            self.gateway.call("read_artifact", {"path": "../secret.txt"})
        (self.artifacts / "model.fbx").write_bytes(b"binary")
        with self.assertRaises(GatewayError):
            self.gateway.call("read_artifact", {"path": "model.fbx"})

    def test_pipeline_actions_are_allowlisted_and_report_real_exit_code(self):
        self.gateway.pipeline.parent.mkdir(parents=True, exist_ok=True)
        self.gateway.pipeline.write_text("# placeholder", encoding="utf-8")
        fake = type("Completed", (), {"returncode": 0, "stdout": "PASS", "stderr": ""})()
        with patch("orchestration.engine_gateway.subprocess.run", return_value=fake) as run:
            result = self.gateway.call("run_pipeline", {"action": "doctor"})
        self.assertIn('"status": "success"', result["content"][0]["text"])
        self.assertEqual(run.call_args.args[0][-1], "doctor")
        with self.assertRaises(GatewayError):
            self.gateway.call("run_pipeline", {"action": "arbitrary-shell"})

    def test_tools_call_returns_structured_tool_error_for_invalid_arguments(self):
        response = self.gateway.handle({
            "jsonrpc": "2.0", "id": 9, "method": "tools/call",
            "params": {"name": "list_artifacts", "arguments": {"unexpected": True}},
        })
        self.assertTrue(response["result"]["isError"])

    def test_notifications_do_not_generate_responses(self):
        response = self.gateway.handle({
            "jsonrpc": "2.0", "method": "notifications/initialized",
        })
        self.assertIsNone(response)


if __name__ == "__main__":
    unittest.main()
