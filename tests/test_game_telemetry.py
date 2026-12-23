from __future__ import annotations

import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from desktop.game_telemetry import GameTelemetryStore, TelemetryValidationError
from desktop.server import make_desktop_handler


def sample(**overrides):
    value = {
        "schema_version": 1,
        "session_id": "test-session-123",
        "fps": 60.0,
        "frame_time_ms": 16.7,
        "memory_static_bytes": 64_000_000,
        "object_count": 1200,
        "node_count": 240,
        "draw_calls": 85,
        "render_objects": 420,
        "render_primitives": 18000,
        "npc_count": 10,
        "vehicle_count": 5,
    }
    value.update(overrides)
    return value


class GameTelemetryStoreTests(unittest.TestCase):
    def test_records_bounded_engine_sample_and_server_timestamp(self):
        store = GameTelemetryStore()
        result = store.record(sample())
        snapshot = store.snapshot()
        self.assertTrue(result["accepted"])
        self.assertTrue(snapshot["connected"])
        self.assertEqual(snapshot["latest"]["fps"], 60.0)
        self.assertEqual(snapshot["latest"]["draw_calls"], 85)
        self.assertGreater(snapshot["latest"]["timestamp"], 0)
        self.assertEqual(len(snapshot["history"]), 1)
        self.assertIn("not total operating-system RSS", snapshot["metrics_note"])

    def test_rejects_missing_and_unrecognized_fields(self):
        store = GameTelemetryStore()
        with self.assertRaisesRegex(TelemetryValidationError, "missing or unrecognized"):
            store.record({"schema_version": 1})
        with self.assertRaisesRegex(TelemetryValidationError, "missing or unrecognized"):
            store.record(sample(password="never"))

    def test_rejects_non_finite_and_out_of_range_metrics(self):
        store = GameTelemetryStore()
        with self.assertRaisesRegex(TelemetryValidationError, "finite number"):
            store.record(sample(fps=float("nan")))
        with self.assertRaisesRegex(TelemetryValidationError, "supported range"):
            store.record(sample(frame_time_ms=1001))

    def test_rejects_boolean_for_integer_counters(self):
        with self.assertRaisesRegex(TelemetryValidationError, "safe integer"):
            GameTelemetryStore().record(sample(draw_calls=True))

    def test_rejects_unknown_schema_and_invalid_session_id(self):
        with self.assertRaisesRegex(TelemetryValidationError, "schema version"):
            GameTelemetryStore().record(sample(schema_version=2))
        with self.assertRaisesRegex(TelemetryValidationError, "session identifier"):
            GameTelemetryStore().record(sample(session_id="../unsafe"))

    def test_limits_each_session_to_ten_samples_per_second(self):
        store = GameTelemetryStore()
        with patch("desktop.game_telemetry.time.monotonic", side_effect=[10.0, 10.01]):
            store.record(sample())
            with self.assertRaisesRegex(TelemetryValidationError, "10 samples"):
                store.record(sample())


class GameTelemetryHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        database = str(Path(self.temp.name) / "tasks.sqlite3")
        self.token = "test-token-that-is-long-enough-for-api"
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_desktop_handler(database, self.token)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def test_dashboard_is_served_as_a_separate_page(self):
        with urlopen(self.base + "/diagnostics.html") as response:
            page = response.read().decode()
        self.assertIn("Game Diagnostics", page)
        self.assertIn("/diagnostics.js", page)

    def test_telemetry_ingest_is_loopback_local_and_does_not_need_browser_token(self):
        request = Request(
            self.base + "/v1/game/telemetry",
            data=json.dumps(sample()).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            self.assertEqual(response.status, 202)
            self.assertTrue(json.loads(response.read().decode())["accepted"])

    def test_dashboard_telemetry_read_requires_bearer_token(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/v1/game/telemetry")
        self.assertEqual(caught.exception.code, 401)

    def test_authenticated_dashboard_receives_latest_sample_and_history(self):
        ingest = Request(
            self.base + "/v1/game/telemetry",
            data=json.dumps(sample()).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urlopen(ingest).close()
        read = Request(
            self.base + "/v1/game/telemetry",
            headers={"Authorization": "Bearer " + self.token},
        )
        with urlopen(read) as response:
            data = json.loads(response.read().decode())
        self.assertTrue(data["connected"])
        self.assertEqual(data["latest"]["fps"], 60.0)
        self.assertEqual(len(data["history"]), 1)

    def test_ingest_rejects_invalid_telemetry(self):
        request = Request(
            self.base + "/v1/game/telemetry",
            data=json.dumps({"schema_version": 1}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 400)

    def test_ingest_rejects_oversized_packet(self):
        request = Request(
            self.base + "/v1/game/telemetry",
            data=b" " * 8193,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 413)


if __name__ == "__main__":
    unittest.main()
