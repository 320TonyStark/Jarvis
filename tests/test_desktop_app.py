from __future__ import annotations

import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from desktop.server import make_desktop_handler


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
            self.assertIn("Jarvis Desktop", body)
            self.assertIn("manifest.webmanifest", body)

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

    def test_rejects_path_traversal(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/%2e%2e/README.md")
        self.assertEqual(caught.exception.code, 404)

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
