#!/usr/bin/env python3
"""Authenticated, loopback-only Streamable HTTP transport for Jarvis MCP.

Expose this local endpoint through a private authenticated tunnel if remote
access is required. The HTTP listener itself never binds a public interface.
"""
from __future__ import annotations

import argparse
import hmac
import ipaddress
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

from orchestration.local_queue import LocalTaskQueue
from orchestration.mcp_server import (
    JarvisMCPServer, MAX_LINE_BYTES, _finite_float, _json_text,
    _reject_json_constant,
)

MAX_HTTP_BODY = MAX_LINE_BYTES
MCP_PATH = "/mcp"


def _is_loopback(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host.lower() == "localhost"


def create_http_server(
    server: JarvisMCPServer,
    host: str,
    port: int,
    token: str,
    allowed_hosts: set[str] | None = None,
) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server requiring a bearer token."""
    if not _is_loopback(host):
        raise ValueError("Jarvis MCP HTTP must bind to a loopback address; use a private tunnel for remote access")
    if not isinstance(token, str) or len(token) < 32:
        raise ValueError("JARVIS_MCP_TOKEN must contain at least 32 characters")
    hosts = {item.lower() for item in (allowed_hosts or set())}
    hosts.update({"localhost", "127.0.0.1", "[::1]", "::1", host.lower()})
    dispatch_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "JarvisMCP"
        sys_version = ""

        def log_message(self, fmt: str, *args: Any) -> None:
            # Avoid logging credentials or full request bodies.
            super().log_message(fmt, *args)

        def _send(self, status: int, body: bytes = b"", content_type: str = "application/json") -> None:
            self.send_response(status)
            if body:
                self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Connection", "close")
            self.end_headers()
            if body:
                self.wfile.write(body)
            self.close_connection = True

        def _authorized(self) -> bool:
            host_header = (urlsplit("//" + self.headers.get("Host", "")).hostname or "").lower()
            if host_header not in hosts:
                self._send(403, b'{"error":"host_not_allowed"}')
                return False
            # Browser origins are deliberately rejected: this endpoint is for
            # native MCP clients/tunnel connectors, not web pages.
            if self.headers.get("Origin"):
                self._send(403, b'{"error":"browser_origin_not_allowed"}')
                return False
            supplied = self.headers.get("Authorization", "")
            prefix = "Bearer "
            candidate = supplied[len(prefix):] if supplied.startswith(prefix) else ""
            if not hmac.compare_digest(candidate.encode("utf-8"), token.encode("utf-8")):
                self._send(401, b'{"error":"unauthorized"}')
                return False
            return True

        def do_POST(self) -> None:
            if urlsplit(self.path).path != MCP_PATH:
                self._send(404, b'{"error":"not_found"}')
                return
            if not self._authorized():
                return
            media_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                self._send(415, b'{"error":"content_type_must_be_application_json"}')
                return
            accept = {part.split(";", 1)[0].strip().lower()
                      for part in self.headers.get("Accept", "").split(",")}
            if not {"application/json", "text/event-stream"}.issubset(accept):
                self._send(406, b'{"error":"accept_must_include_application_json_and_text_event_stream"}')
                return
            if self.headers.get("Transfer-Encoding"):
                self._send(400, b'{"error":"transfer_encoding_not_supported"}')
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send(411, b'{"error":"content_length_required"}')
                return
            if length < 1 or length > MAX_HTTP_BODY:
                self._send(413, b'{"error":"request_body_too_large_or_empty"}')
                return
            raw = self.rfile.read(length)
            if len(raw) != length:
                self._send(400, b'{"error":"incomplete_request_body"}')
                return
            try:
                message = json.loads(
                    raw.decode("utf-8"),
                    parse_float=_finite_float,
                    parse_constant=_reject_json_constant,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
                self._send(400, b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}')
                return
            try:
                with dispatch_lock:
                    response = server.handle(message)
            except Exception:
                request_id = message.get("id") if isinstance(message, dict) else None
                response = server._error(request_id, -32603, "Internal server error")
            if response is None:
                self._send(202)
                return
            body = _json_text(response).encode("utf-8")
            self._send(200, body)

        def do_GET(self) -> None:
            if not self._authorized():
                return
            if urlsplit(self.path).path != MCP_PATH:
                self._send(404, b'{"error":"not_found"}')
                return
            # Stateless mode intentionally does not offer server-initiated
            # notifications or resumable SSE streams.
            self._send(405, b'{"error":"GET_not_supported_in_stateless_mode"}')

        def do_DELETE(self) -> None:
            if not self._authorized():
                return
            self._send(405, b'{"error":"sessions_not_supported"}')

        def do_PUT(self) -> None:
            self._send(405, b'{"error":"method_not_allowed"}')

    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    return httpd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="orchestration/local_tasks.sqlite3")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--token-env", default="JARVIS_MCP_TOKEN")
    parser.add_argument("--allowed-host", action="append", default=[])
    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env, "")
    try:
        queue = LocalTaskQueue(args.db)
        server = JarvisMCPServer(queue)
        httpd = create_http_server(server, args.host, args.port, token, set(args.allowed_host))
    except Exception as exc:
        parser.exit(2, f"Jarvis MCP HTTP startup failed: {type(exc).__name__}: {str(exc)[:300]}\n")
    print(f"Jarvis MCP Streamable HTTP listening on http://{args.host}:{httpd.server_port}{MCP_PATH}", flush=True)
    print("Loopback only. Put a private authenticated TLS tunnel in front for remote access.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
