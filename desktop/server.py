#!/usr/bin/env python3
"""Launch the installable Jarvis Desktop PWA and its local AI worker."""
from __future__ import annotations

import argparse
import mimetypes
import os
import secrets
import signal
import json
import subprocess
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from orchestration.local_queue import LocalTaskQueue
from orchestration.remote_api import DEFAULT_DB, make_handler

ROOT = Path(__file__).resolve().parents[1]
STATIC_ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "qwen2.5-coder:1.5b"


def make_desktop_handler(database: str, token: str):
    api_handler = make_handler(LocalTaskQueue(database), token)

    class DesktopHandler(api_handler):
        def do_GET(self) -> None:  # noqa: N802
            path = urlsplit(self.path).path
            if path == "/app-config":
                content = json.dumps({"token": token}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(content)
                return
            if path.startswith("/v1/"):
                return super().do_GET()
            relative = "index.html" if path == "/" else path.lstrip("/")
            candidate = (STATIC_ROOT / relative).resolve()
            if STATIC_ROOT.resolve() not in candidate.parents or not candidate.is_file():
                self.send_error(404)
                return
            content = candidate.read_bytes()
            content_type, _ = mimetypes.guess_type(candidate.name)
            if candidate.name == "manifest.webmanifest":
                content_type = "application/manifest+json"
            self.send_response(200)
            self.send_header("Content-Type", (content_type or "application/octet-stream") + ("; charset=utf-8" if (content_type or "").startswith(("text/", "application/javascript")) else ""))
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache" if candidate.name == "index.html" else "public, max-age=300")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

    return DesktopHandler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL))
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--no-worker", action="store_true", help="do not start a worker (use an existing one)")
    args = parser.parse_args(argv)
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        parser.error("Jarvis Desktop only supports loopback binding")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    token = secrets.token_urlsafe(36)
    worker = None
    if not args.no_worker:
        worker_cmd = [
            sys.executable, str(ROOT / "orchestration" / "ai_worker.py"),
            "--db", args.db, "--workspace", args.workspace, "--model", args.model,
            "--watch", "--max-tasks", "0", "--worker-id", "jarvis-desktop",
        ]
        worker = subprocess.Popen(worker_cmd, cwd=ROOT)
    server = ThreadingHTTPServer((args.host, args.port), make_desktop_handler(args.db, token))
    server.daemon_threads = True
    print("Jarvis Desktop is running.", flush=True)
    print(f"Open: http://{args.host}:{args.port}", flush=True)
    print(f"Control token: {token}", flush=True)
    print("Keep this window open while using Jarvis. Press Ctrl+C to stop.", flush=True)
    def request_shutdown(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, request_shutdown)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if worker is not None and worker.poll() is None:
            worker.terminate()
            try:
                worker.wait(timeout=8)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
