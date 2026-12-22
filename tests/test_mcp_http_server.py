import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from orchestration.mcp_server import JarvisMCPServer
from orchestration.mcp_http_server import create_http_server

TOKEN = "test-token-that-is-at-least-32-characters-long"


class MCPHTTPTransportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        queue = LocalTaskQueue(Path(self.temp_dir.name) / "tasks.sqlite3")
        self.httpd = create_http_server(JarvisMCPServer(queue), "127.0.0.1", 0, TOKEN)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.httpd.server_port

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def post(self, payload, token=TOKEN, path="/mcp", accept="application/json, text/event-stream"):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {"Content-Type": "application/json", "Accept": accept,
                   "Content-Length": str(len(payload))}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        connection.request("POST", path, body=payload, headers=headers)
        response = connection.getresponse()
        body, status = response.read(), response.status
        connection.close()
        return status, body

    def test_initialize_over_authenticated_http(self):
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "test", "version": "1"}}}).encode()
        status, body = self.post(payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["result"]["protocolVersion"], "2024-11-05")

    def test_tools_call_round_trip_over_http(self):
        payload = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "list_tasks", "arguments": {}}}).encode()
        status, body = self.post(payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["result"]["content"][0]["text"], "[]")

    def test_rejects_missing_or_wrong_bearer_token(self):
        payload = b'{"jsonrpc":"2.0","id":1,"method":"ping"}'
        for token in (None, "wrong-token"):
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
            headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
            if token is not None:
                headers["Authorization"] = "Bearer " + token
            connection.request("POST", "/mcp", body=payload, headers=headers)
            response = connection.getresponse()
            response.read()
            self.assertEqual(response.status, 401)
            connection.close()

    def test_rejects_browser_origin(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("POST", "/mcp", body=b'{"jsonrpc":"2.0","id":1,"method":"ping"}',
            headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream",
                     "Origin": "https://untrusted.example"})
        response = connection.getresponse()
        response.read()
        self.assertEqual(response.status, 403)
        connection.close()

    def test_rejects_missing_mcp_accept_types(self):
        status, _ = self.post(b'{"jsonrpc":"2.0","id":1,"method":"ping"}', accept="application/json")
        self.assertEqual(status, 406)

    def test_rejects_oversized_body(self):
        # Advertise an over-limit body without transmitting it. The server must
        # reject from Content-Length before attempting to read or allocate it.
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.putrequest("POST", "/mcp")
        connection.putheader("Content-Type", "application/json")
        connection.putheader("Accept", "application/json, text/event-stream")
        connection.putheader("Authorization", "Bearer " + TOKEN)
        connection.putheader("Content-Length", "1000001")
        connection.endheaders()
        response = connection.getresponse()
        self.assertEqual(response.status, 413)
        response.read()
        connection.close()

    def test_rejects_non_loopback_bind(self):
        queue = LocalTaskQueue(Path(self.temp_dir.name) / "other.sqlite3")
        with self.assertRaisesRegex(ValueError, "loopback"):
            create_http_server(JarvisMCPServer(queue), "0.0.0.0", 0, TOKEN)

    def test_requires_long_token(self):
        queue = LocalTaskQueue(Path(self.temp_dir.name) / "third.sqlite3")
        with self.assertRaisesRegex(ValueError, "32 characters"):
            create_http_server(JarvisMCPServer(queue), "127.0.0.1", 0, "short")


if __name__ == "__main__":
    unittest.main()
