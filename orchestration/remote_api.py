#!/usr/bin/env python3
"""Authenticated, bounded HTTP control plane for a single-host Jarvis queue.

This is a control API, not a worker host or distributed database. Put it behind
a TLS-terminating reverse proxy before allowing non-loopback network access.
"""
from __future__ import annotations

import argparse
import hmac
import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

try:
    from .local_queue import LocalTaskQueue, QueueError
except ImportError:  # pragma: no cover - direct script execution
    from local_queue import LocalTaskQueue, QueueError

DEFAULT_DB = Path(__file__).with_name("local_tasks.sqlite3")
MAX_BODY_BYTES = 40 * 1024
MAX_LIST_LIMIT = 100
MIN_TOKEN_LENGTH = 32


def _finite_float(value: str) -> float:
    """Parse a JSON number and reject overflow to non-standard Infinity."""
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON numbers are not permitted")
    return number


def _reject_json_constant(value: str) -> None:
    """Reject JavaScript-style NaN/Infinity tokens, which JSON does not allow."""
    raise ValueError(f"Invalid JSON numeric constant: {value}")


def _public_task(task: dict[str, Any]) -> dict[str, Any]:
    """Return task state without exposing submitted prompts or payloads."""
    return {
        "task_id": task["id"],
        "title": task["title"],
        "status": task["status"],
        "created_at": task["created_at"],
        "updated_at": task["updated_at"],
        "attempts": task["attempts"],
        "result": task.get("result"),
        "error": task.get("error"),
    }


def make_handler(queue: LocalTaskQueue, token: str):
    if len(token) < MIN_TOKEN_LENGTH:
        raise ValueError(f"Bearer token must contain at least {MIN_TOKEN_LENGTH} characters")

    class Handler(BaseHTTPRequestHandler):
        server_version = "JarvisControl/1"

        def log_message(self, _format: str, *_args: Any) -> None:
            # Avoid leaking client-supplied paths or credentials into access logs.
            return

        def _send(self, status: int, value: dict[str, Any]) -> None:
            try:
                encoded = json.dumps(value, sort_keys=True, allow_nan=False).encode("utf-8")
            except (TypeError, ValueError):
                status = 500
                encoded = b'{"error":"response_serialization_failed"}'
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(encoded)

        def _authorized(self) -> bool:
            supplied = self.headers.get("Authorization", "")
            expected = "Bearer " + token
            if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
                self._send(401, {"error": "unauthorized"})
                return False
            return True

        def _read_json(self) -> dict[str, Any] | None:
            raw_length = self.headers.get("Content-Length")
            if raw_length is None:
                self._send(411, {"error": "content_length_required"})
                return None
            try:
                length = int(raw_length)
            except ValueError:
                self._send(400, {"error": "invalid_content_length"})
                return None
            if length < 0 or length > MAX_BODY_BYTES:
                self._send(413, {"error": "request_too_large"})
                return None
            if self.headers.get_content_type() != "application/json":
                self._send(415, {"error": "application_json_required"})
                return None
            try:
                value = json.loads(
                    self.rfile.read(length).decode("utf-8"),
                    parse_float=_finite_float, parse_constant=_reject_json_constant,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
                self._send(400, {"error": "invalid_json"})
                return None
            if not isinstance(value, dict):
                self._send(400, {"error": "json_object_required"})
                return None
            return value

        def do_GET(self) -> None:  # noqa: N802
            if not self._authorized():
                return
            parsed = urlsplit(self.path)
            if parsed.path == "/v1/health":
                self._send(200, queue.health_snapshot())
                return
            if parsed.path == "/v1/tasks":
                query = parse_qs(parsed.query)
                try:
                    limit = int(query.get("limit", ["50"])[0])
                except (TypeError, ValueError):
                    self._send(400, {"error": "invalid_limit"})
                    return
                if not 1 <= limit <= MAX_LIST_LIMIT:
                    self._send(400, {"error": "limit_out_of_range", "maximum": MAX_LIST_LIMIT})
                    return
                tasks = queue.list_tasks()
                self._send(200, {"tasks": [_public_task(item) for item in tasks[-limit:]]})
                return
            prefix = "/v1/tasks/"
            if parsed.path.startswith(prefix):
                task_id = parsed.path[len(prefix):]
                if not task_id or "/" in task_id:
                    self._send(404, {"error": "not_found"})
                    return
                task = queue.get_task(task_id)
                if task is None:
                    self._send(404, {"error": "not_found"})
                else:
                    self._send(200, _public_task(task))
                return
            self._send(404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._authorized():
                return
            parsed = urlsplit(self.path)
            value = self._read_json()
            if value is None:
                return
            if parsed.path == "/v1/tasks":
                title = value.get("title")
                payload = value.get("payload", {})
                dedupe_key = value.get("dedupe_key")
                if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
                    self._send(400, {"error": "title_must_be_1_to_200_characters"})
                    return
                if not isinstance(payload, dict):
                    self._send(400, {"error": "payload_must_be_object"})
                    return
                if len(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")) > MAX_BODY_BYTES:
                    self._send(413, {"error": "payload_too_large"})
                    return
                if dedupe_key is not None and (
                    not isinstance(dedupe_key, str) or not 1 <= len(dedupe_key.strip()) <= 200
                ):
                    self._send(400, {"error": "invalid_dedupe_key"})
                    return
                try:
                    task_id = queue.enqueue(title, payload, dedupe_key)
                except QueueError as exc:
                    self._send(400, {"error": str(exc)})
                    return
                self._send(202, {"task_id": task_id, "status": "queued"})
                return
            prefix = "/v1/tasks/"
            if parsed.path.startswith(prefix) and parsed.path.endswith("/cancel"):
                task_id = parsed.path[len(prefix):-len("/cancel")].strip("/")
                reason = value.get("reason")
                if not task_id or not isinstance(reason, str):
                    self._send(400, {"error": "task_id_and_reason_required"})
                    return
                try:
                    queue.cancel(task_id, "remote_api", reason)
                except QueueError as exc:
                    status = 404 if str(exc) == "Task not found" else 409
                    self._send(status, {"error": str(exc)})
                    return
                self._send(200, {"task_id": task_id, "status": "cancelled"})
                return
            self._send(404, {"error": "not_found"})

    return Handler


def create_server(
    host: str, port: int, database: str | Path, token: str,
    allow_remote: bool = False,
) -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "::1", "localhost") and not allow_remote:
        raise ValueError("non-loopback bind requires allow_remote=True")
    queue = LocalTaskQueue(database)
    server = ThreadingHTTPServer((host, port), make_handler(queue, token))
    server.daemon_threads = True
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--allow-remote", action="store_true",
                        help="allow a non-loopback bind; use only behind a TLS proxy")
    parser.add_argument("--token-env", default="JARVIS_CONTROL_TOKEN")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env, "")
    if len(token) < MIN_TOKEN_LENGTH:
        parser.error(f"{args.token_env} must be set to a random secret of at least {MIN_TOKEN_LENGTH} characters")
    if args.host not in ("127.0.0.1", "::1", "localhost") and not args.allow_remote:
        parser.error("non-loopback bind requires --allow-remote")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    server = create_server(args.host, args.port, args.db, token, allow_remote=args.allow_remote)
    print(f"Jarvis control API listening on {args.host}:{args.port}; database={args.db}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
