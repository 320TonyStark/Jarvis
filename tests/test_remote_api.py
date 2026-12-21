import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from orchestration.remote_api import MAX_BODY_BYTES, create_server, make_handler


TOKEN = "test-secret-token-that-is-at-least-32-characters"


class RemoteApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "queue.sqlite3"
        self.queue = LocalTaskQueue(self.database)
        self.server = create_server("127.0.0.1", 0, self.database, TOKEN)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, method, path, value=None, token=TOKEN, raw=None, content_type="application/json"):
        data = raw if raw is not None else (
            json.dumps(value).encode("utf-8") if value is not None else None
        )
        headers = {"Content-Type": content_type}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            response = urllib.request.urlopen(req, timeout=3)
        except urllib.error.HTTPError as exc:
            response = exc
        return response.code, json.loads(response.read().decode("utf-8"))

    def test_requires_bearer_token_before_any_queue_access(self):
        status, body = self.request("POST", "/v1/tasks", {"title": "hidden"}, token="wrong")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "unauthorized")
        self.assertEqual(self.queue.list_tasks(), [])

    def test_submit_dedupe_and_retrieve_without_disclosing_payload(self):
        value = {"title": "Build a prototype", "payload": {"brief": "private prompt"},
                 "dedupe_key": "remote:prototype"}
        status, created = self.request("POST", "/v1/tasks", value)
        self.assertEqual(status, 202)
        status, duplicate = self.request("POST", "/v1/tasks", value)
        self.assertEqual(status, 202)
        self.assertEqual(created["task_id"], duplicate["task_id"])

        status, task = self.request("GET", "/v1/tasks/" + created["task_id"])
        self.assertEqual(status, 200)
        self.assertEqual(task["status"], "queued")
        self.assertNotIn("payload", task)
        self.assertNotIn("private prompt", json.dumps(task))

    def test_list_is_bounded_and_health_does_not_expose_task_content(self):
        self.queue.enqueue("one", {"secret_prompt": "do not leak"})
        status, listing = self.request("GET", "/v1/tasks?limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(listing["tasks"]), 1)
        self.assertNotIn("payload", listing["tasks"][0])
        status, health = self.request("GET", "/v1/health")
        self.assertEqual(status, 200)
        self.assertNotIn("secret_prompt", json.dumps(health))

    def test_rejects_invalid_limits_payloads_and_oversized_bodies(self):
        status, _ = self.request("GET", "/v1/tasks?limit=1000")
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/v1/tasks", {"title": "bad", "payload": []})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/v1/tasks", raw=b"x" * (MAX_BODY_BYTES + 1))
        self.assertEqual(status, 413)


    def test_rejects_non_finite_json_numbers(self):
        for raw in (
            b'{"title":"NaN","payload":{"value":NaN}}',
            b'{"title":"Infinity","payload":{"value":Infinity}}',
            b'{"title":"Overflow","payload":{"value":1e999}}',
        ):
            with self.subTest(raw=raw):
                status, body = self.request("POST", "/v1/tasks", raw=raw)
                self.assertEqual(status, 400)
                self.assertEqual(body["error"], "invalid_json")
        self.assertEqual(self.queue.list_tasks(), [])

    def test_cancel_endpoint_revokes_queued_work(self):
        task_id = self.queue.enqueue("cancel me", {})
        status, result = self.request(
            "POST", f"/v1/tasks/{task_id}/cancel", {"reason": "operator stopped it"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(self.queue.get_task(task_id)["status"], "cancelled")

    def test_server_factory_requires_explicit_remote_bind_opt_in(self):
        with self.assertRaisesRegex(ValueError, "allow_remote"):
            create_server("0.0.0.0", 0, self.database, TOKEN)

    def test_handler_rejects_short_tokens(self):
        with self.assertRaisesRegex(ValueError, "at least"):
            make_handler(self.queue, "too-short")


if __name__ == "__main__":
    unittest.main()
