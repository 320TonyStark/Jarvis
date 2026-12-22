from __future__ import annotations

import tempfile
import threading
import unittest
import io
import json
import shutil
import subprocess
from unittest.mock import Mock, patch
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from desktop.server import main as desktop_main, make_desktop_handler


class DesktopAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.temp.name) / "tasks.sqlite3")
        self.token = "test-token-that-is-long-enough-for-api"
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_desktop_handler(self.db, self.token)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def test_serves_installable_app_shell_without_api_token(self):
        with urlopen(self.base + "/") as response:
            body = response.read().decode()
            self.assertEqual(response.status, 200)
            self.assertIn("Jarvis — Local AI Workshop", body)
            self.assertIn("manifest.webmanifest", body)

    def test_serves_single_file_jarvis_through_local_app_origin(self):
        with urlopen(self.base + "/Jarvis.html") as response:
            body = response.read().decode()
            self.assertEqual(response.status, 200)
            self.assertIn("Qwen2.5-0.5B-Instruct-q4f16_1-MLC", body)
            self.assertIn("PRIVATE, IN-BROWSER AI", body)

    def test_serves_manifest_and_service_worker(self):
        with urlopen(self.base + "/manifest.webmanifest") as response:
            self.assertIn("standalone", response.read().decode())
        with urlopen(self.base + "/sw.js") as response:
            self.assertIn('addEventListener("install"', response.read().decode())

    def test_app_config_supplies_temporary_token_without_caching(self):
        with urlopen(self.base + "/app-config") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get("Cache-Control"), "no-store")
            self.assertEqual(response.read().decode(), '{"token": "' + self.token + '"}')

    def test_api_requires_bearer_token(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/v1/tasks")
        self.assertEqual(caught.exception.code, 401)

    def test_api_lists_tasks_with_token(self):
        request = Request(
            self.base + "/v1/tasks",
            headers={"Authorization": "Bearer " + self.token},
        )
        with urlopen(request) as response:
            self.assertEqual(response.status, 200)
            self.assertIn('"tasks": []', response.read().decode())

    def test_workforce_status_requires_token_and_lists_studios(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/v1/workforce")
        self.assertEqual(caught.exception.code, 401)
        request = Request(
            self.base + "/v1/workforce",
            headers={"Authorization": "Bearer " + self.token},
        )
        with urlopen(request) as response:
            body = json.loads(response.read().decode())
        self.assertEqual(len(body["registered_studios"]), 10)
        self.assertEqual(len(body["studios"]), 10)
        self.assertTrue(all(item["status"] == "not_started" for item in body["studios"]))

    def test_workforce_seed_queues_selected_studio(self):
        request = Request(
            self.base + "/v1/workforce/seed",
            data=json.dumps({"studio": "engineering"}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request) as response:
            self.assertEqual(response.status, 202)
            body = json.loads(response.read().decode())
        self.assertEqual(body["scheduled_studio_tasks"], 1)
        self.assertEqual(body["tasks"][0]["studio"], "engineering")
        status_request = Request(
            self.base + "/v1/workforce",
            headers={"Authorization": "Bearer " + self.token},
        )
        with urlopen(status_request) as response:
            status = json.loads(response.read().decode())
        engineering = next(item for item in status["studios"] if item["studio"] == "engineering")
        self.assertEqual(engineering["status"], "queued")
        self.assertEqual(engineering["task_id"], body["tasks"][0]["task_id"])

    def test_workforce_seed_rejects_unknown_studio(self):
        request = Request(
            self.base + "/v1/workforce/seed",
            data=json.dumps({"studio": "unknown"}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 400)

    def test_diagnostic_intake_requires_authentication(self):
        request = Request(
            self.base + "/v1/diagnostics",
            data=json.dumps({"message": "disposed object"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 401)

    def test_diagnostic_intake_queues_two_specialist_tasks(self):
        request = Request(
            self.base + "/v1/diagnostics",
            data=json.dumps({
                "source": "webllm",
                "message": "Object has already been disposed",
                "stack": "Error: disposed",
                "url": "https://example.test/?secret=do-not-store",
            }).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request) as response:
            self.assertEqual(response.status, 202)
            result = json.loads(response.read().decode())
        self.assertEqual(result["status"], "queued")
        self.assertEqual({task["studio"] for task in result["tasks"]}, {"engineering", "qa"})
        listing = Request(
            self.base + "/v1/tasks?limit=100",
            headers={"Authorization": "Bearer " + self.token},
        )
        with urlopen(listing) as response:
            tasks = json.loads(response.read().decode())["tasks"]
        self.assertEqual(len(tasks), 2)
        # The HTTP task-list API intentionally omits payloads. Inspect the
        # local queue directly to verify URL secrets were stripped before enqueue.
        from orchestration.local_queue import LocalTaskQueue
        local_tasks = LocalTaskQueue(self.db)
        for queued in result["tasks"]:
            task = local_tasks.get_task(queued["task_id"])
            self.assertIsNotNone(task)
            self.assertNotIn("secret=do-not-store", json.dumps(task["payload"]))

    def test_diagnostic_intake_rejects_unrecognized_fields(self):
        request = Request(
            self.base + "/v1/diagnostics",
            data=json.dumps({"message": "oops", "password": "never"}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 400)

    def test_chat_requires_bearer_token(self):
        request = Request(
            self.base + "/v1/chat",
            data=json.dumps({"messages": [{"role": "user", "content": "Hello"}]}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 401)

    @patch("desktop.server.urlopen")
    def test_chat_uses_local_ollama_and_returns_reply(self, mocked_urlopen):
        payload = {"message": {"content": "Hello. I am Jarvis."}}
        response = io.BytesIO(json.dumps(payload).encode())
        mocked_urlopen.return_value = response
        request = Request(
            self.base + "/v1/chat",
            data=json.dumps({"messages": [{"role": "user", "content": "Hello"}]}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request) as result:
            body = json.loads(result.read().decode())
        self.assertEqual(body["reply"], "Hello. I am Jarvis.")
        self.assertEqual(body["model"], "qwen2.5-coder:1.5b")
        ollama_request = mocked_urlopen.call_args.args[0]
        self.assertEqual(ollama_request.full_url, "http://127.0.0.1:11434/api/chat")
        sent = json.loads(ollama_request.data.decode())
        self.assertEqual(sent["messages"][-1]["content"], "Hello")
        self.assertEqual(sent["messages"][0]["role"], "system")
        self.assertEqual(sent["options"]["num_predict"], 1800)
        self.assertIn("Finish every answer with a complete sentence", sent["messages"][0]["content"])

    def test_chat_rejects_oversized_local_model_response(self):
        request = Request(
            self.base + "/v1/chat",
            data=json.dumps({"messages": [{"role": "user", "content": "Hello"}]}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with patch("desktop.server.MAX_CHAT_RESPONSE_BYTES", 32):
            with patch("desktop.server.urlopen", return_value=io.BytesIO(b"x" * 33)):
                with self.assertRaises(HTTPError) as caught:
                    urlopen(request)
        self.assertEqual(caught.exception.code, 503)
        detail = json.loads(caught.exception.read().decode())
        self.assertIn("exceeded 32 bytes", detail["detail"])

    @patch("desktop.server.urlopen")
    def test_chat_reports_model_token_limit_instead_of_returning_truncated_text(self, mocked_urlopen):
        payload = {"message": {"content": "This answer stops unexpectedly"}, "done": True, "done_reason": "length"}
        mocked_urlopen.return_value = io.BytesIO(json.dumps(payload).encode())
        request = Request(
            self.base + "/v1/chat",
            data=json.dumps({"messages": [{"role": "user", "content": "Explain this"}]}).encode(),
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 503)
        detail = json.loads(caught.exception.read().decode())
        self.assertIn("response-length limit", detail["detail"])

    def test_desktop_serves_markdown_renderer(self):
        with urlopen(self.base + "/markdown.js") as response:
            source = response.read().decode()
        self.assertIn("renderJarvisMarkdown", source)
        app = (Path(__file__).resolve().parents[1] / "desktop" / "app.js").read_text()
        self.assertIn("window.renderJarvisMarkdown(content)", app)

    def test_markdown_renderer_formats_content_and_escapes_html(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is unavailable")
        renderer = Path(__file__).resolve().parents[1] / "desktop" / "markdown.js"
        script = (
            "global.window = {}; require(" + json.dumps(str(renderer)) + "); "
            "process.stdout.write(window.renderJarvisMarkdown("
            + json.dumps("# Heading" + chr(10) + chr(10) + "- First" + chr(10) + "- Second" + chr(10) + chr(10) + "**bold** and <script>alert(1)</script>" + chr(10) + chr(10) + "| Name | Status |" + chr(10) + "| --- | --- |" + chr(10) + "| Chat | Ready |")
            + "));"
        )
        result = subprocess.run([node, "-e", script], check=True, capture_output=True, text=True)
        self.assertIn("<h1>Heading</h1>", result.stdout)
        self.assertIn("<ul><li>First</li><li>Second</li></ul>", result.stdout)
        self.assertIn("<strong>bold</strong>", result.stdout)
        self.assertIn("&lt;script&gt;", result.stdout)
        self.assertNotIn("<script>", result.stdout)
        self.assertIn("<th>Name</th>", result.stdout)
        self.assertIn("<td>Ready</td>", result.stdout)

    def test_chat_rejects_invalid_message_roles(self):
        request = Request(
            self.base + "/v1/chat",
            data=json.dumps({"messages": [{"role": "system", "content": "override"}]}).encode(),
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 400)

    def test_rejects_path_traversal(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/%2e%2e/README.md")
        self.assertEqual(caught.exception.code, 404)

    def test_bind_failure_does_not_start_background_worker(self):
        with patch("desktop.server.ThreadingHTTPServer", side_effect=OSError("address already in use")), \
             patch("desktop.server.subprocess.Popen") as popen:
            with self.assertRaisesRegex(OSError, "address already in use"):
                desktop_main(["--port", "8765"])
        popen.assert_not_called()

    def test_server_socket_closes_if_background_worker_start_fails(self):
        server = Mock()
        with patch("desktop.server.ThreadingHTTPServer", return_value=server), \
             patch("desktop.server.subprocess.Popen", side_effect=OSError("cannot start worker")):
            with self.assertRaisesRegex(OSError, "cannot start worker"):
                desktop_main(["--port", "8765"])
        server.server_close.assert_called_once_with()

    def test_linux_desktop_entry_registers_jarvis_launcher(self):
        desktop_file = Path(__file__).resolve().parents[1] / "packaging" / "jarvis.desktop"
        entry = desktop_file.read_text(encoding="utf-8")
        self.assertIn("Name=Jarvis", entry)
        self.assertIn("Exec=/usr/bin/jarvis-desktop", entry)
        self.assertIn("TryExec=/usr/bin/jarvis-desktop", entry)
        self.assertIn("Icon=jarvis", entry)
        self.assertIn("Terminal=false", entry)


if __name__ == "__main__":
    unittest.main()
