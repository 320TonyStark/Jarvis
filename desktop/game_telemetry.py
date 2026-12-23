"""Bounded in-memory telemetry store for the local Godot game process."""
from __future__ import annotations

import math
import re
import threading
import time
from collections import deque
from typing import Any

SESSION_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")
INTEGER_FIELDS = (
    "memory_static_bytes", "object_count", "node_count", "draw_calls",
    "render_objects", "render_primitives", "npc_count", "vehicle_count",
)
FLOAT_FIELDS = ("fps", "frame_time_ms")
REQUIRED_FIELDS = {
    "schema_version", "session_id", *INTEGER_FIELDS, *FLOAT_FIELDS,
}
MAX_SAMPLES = 300
MAX_RATE_HZ = 10.0


class TelemetryValidationError(ValueError):
    """Raised when a game telemetry packet is malformed or outside safe bounds."""


class GameTelemetryStore:
    """Thread-safe, bounded latest-session telemetry with server-side timestamps."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._samples: deque[dict[str, Any]] = deque(maxlen=MAX_SAMPLES)
        self._last_monotonic: dict[str, float] = {}

    @staticmethod
    def _integer(value: Any, field: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 9_007_199_254_740_991:
            raise TelemetryValidationError(f"{field} must be a non-negative safe integer")
        return value

    @staticmethod
    def _number(value: Any, field: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TelemetryValidationError(f"{field} must be a finite number")
        number = float(value)
        if not math.isfinite(number):
            raise TelemetryValidationError(f"{field} must be a finite number")
        if not 0.0 <= number <= 1000.0:
            raise TelemetryValidationError(f"{field} is outside the supported range")
        return number

    def record(self, packet: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(packet, dict) or set(packet) != REQUIRED_FIELDS:
            raise TelemetryValidationError("telemetry packet has missing or unrecognized fields")
        if packet["schema_version"] != 1:
            raise TelemetryValidationError("unsupported telemetry schema version")
        session_id = packet["session_id"]
        if not isinstance(session_id, str) or not SESSION_PATTERN.fullmatch(session_id):
            raise TelemetryValidationError("invalid game session identifier")

        sample: dict[str, Any] = {
            "session_id": session_id,
            "timestamp": time.time(),
        }
        for field in FLOAT_FIELDS:
            sample[field] = self._number(packet[field], field)
        for field in INTEGER_FIELDS:
            sample[field] = self._integer(packet[field], field)

        now = time.monotonic()
        with self._lock:
            previous = self._last_monotonic.get(session_id)
            if previous is not None and now - previous < 1.0 / MAX_RATE_HZ:
                raise TelemetryValidationError("telemetry rate exceeds 10 samples per second")
            self._last_monotonic[session_id] = now
            # Keep rate-limit state bounded if a local client changes session IDs.
            if len(self._last_monotonic) > 8:
                oldest = next(iter(self._last_monotonic))
                if oldest != session_id:
                    self._last_monotonic.pop(oldest, None)
            self._samples.append(sample)
        return {"accepted": True, "timestamp": sample["timestamp"]}

    def snapshot(self) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            history = list(self._samples)
        latest = history[-1] if history else None
        age = max(0.0, now - latest["timestamp"]) if latest else None
        return {
            "schema_version": 1,
            "connected": bool(latest and age is not None and age <= 3.0),
            "last_seen": latest["timestamp"] if latest else None,
            "sample_age_seconds": age,
            "latest": latest,
            "history": history,
            "history_limit": MAX_SAMPLES,
            "metrics_note": (
                "Memory is Godot's MEMORY_STATIC monitor, not total operating-system RSS. "
                "CPU/GPU utilization is not exposed by this portable Godot telemetry feed."
            ),
        }
