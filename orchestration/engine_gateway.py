#!/usr/bin/env python3
"""Authenticated, loopback-only MCP gateway for Jarvis engine inspection.

This is a stateless Streamable-HTTP-compatible JSON-RPC endpoint. Put a trusted
private tunnel in front of it; never bind this server to a public interface.
"""
from __future__ import annotations

import argparse
import base64
import hmac
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "game" / "Unreal"
ARTIFACTS = PROJECT / "Artifacts"
PIPELINE = ROOT / "scripts" / "game_pipeline.py"
BLENDER_PREVIEW = ROOT / "scripts" / "blender" / "render_preview.py"
MAX_BODY = 1_000_000
MAX_TEXT_ARTIFACT = 256_000
PIPELINE_TIMEOUT = 30 * 60
_PIPELINE_LOCK = threading.Lock()


class GatewayError(ValueError):
    """A safe, user-correctable gateway error."""


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


class EngineGateway:
    """Small allowlisted interface to the local UE/Blender project."""

    def __init__(self, root: Path = ROOT, token: str | None = None):
        self.root = root.resolve()
        self.project = self.root / "game" / "Unreal"
        self.artifacts = self.project / "Artifacts"
        self.pipeline = self.root / "scripts" / "game_pipeline.py"
        self.preview_script = self.root / "scripts" / "blender" / "render_preview.py"
        self.token = token if token is not None else os.environ.get("JARVIS_MCP_TOKEN", "")
        self.allowed_origins = {
            item.strip() for item in os.environ.get("JARVIS_MCP_ALLOWED_ORIGINS", "").split(",")
            if item.strip()
        }

    def authenticate(self, supplied: str | None) -> bool:
        return bool(self.token) and bool(supplied) and hmac.compare_digest(self.token, supplied)

    def origin_allowed(self, origin: str | None) -> bool:
        return not origin or origin in self.allowed_origins

    def tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "engine_status", "description": "Check local Unreal Engine, Blender, project and generated-asset readiness.",
             "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
            {"name": "inspect_project", "description": "Inspect a bounded file tree and selected project metadata. Does not read arbitrary files.",
             "inputSchema": {"type": "object", "properties": {"subpath": {"type": "string", "enum": ["", "game/Unreal", "game/Unreal/Config", "game/Unreal/Source", "game/Unreal/Content", "game/Unreal/Artifacts"]}},
                             "additionalProperties": False}},
            {"name": "run_pipeline", "description": "Run one allowlisted local Jarvis pipeline action. Build/import/generation change local project state.",
             "inputSchema": {"type": "object", "properties": {"action": {"type": "string", "enum": ["doctor", "generate-assets", "import-assets", "build"]}},
                             "required": ["action"], "additionalProperties": False}},
            {"name": "list_artifacts", "description": "List generated files in the Unreal Artifacts directory.",
             "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
            {"name": "read_artifact", "description": "Read a generated text artifact or return a generated image as MCP image content. Path must be inside Unreal Artifacts.",
             "inputSchema": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 240}},
                             "required": ["path"], "additionalProperties": False}},
            {"name": "render_blender_preview", "description": "Render the generated modular city Blender file to a PNG preview using the installed Blender executable.",
             "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        ]

    def _tool_result(self, value: Any) -> dict[str, Any]:
        return {"content": [{"type": "text", "text": _json(value)}]}

    def _pipeline(self, action: str) -> dict[str, Any]:
        if action not in {"doctor", "generate-assets", "import-assets", "build"}:
            raise GatewayError("Unsupported pipeline action")
        if not self.pipeline.is_file():
            raise GatewayError("Jarvis game pipeline script is missing")
        with _PIPELINE_LOCK:
            try:
                completed = subprocess.run(
                    [sys.executable, str(self.pipeline), action],
                    cwd=self.root, capture_output=True, text=True, errors="replace",
                    timeout=PIPELINE_TIMEOUT, check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise GatewayError(f"Pipeline action timed out after {PIPELINE_TIMEOUT} seconds") from exc
        output = (completed.stdout or "") + (completed.stderr or "")
        return {"action": action, "exit_code": completed.returncode,
                "status": "success" if completed.returncode == 0 else "failed",
                "output_tail": output[-24000:]}

    def _status(self) -> dict[str, Any]:
        sys.path.insert(0, str(self.root))
        try:
            from scripts.game_pipeline import find_blender, find_editor, build_tool
            blender = find_blender()
            editor = find_editor()
            builder = build_tool()
        except Exception as exc:
            return {"status": "error", "error": f"Could not inspect toolchain: {type(exc).__name__}: {exc}"}
        descriptor_path = self.project / "EpicGame.uproject"
        descriptor: dict[str, Any] = {}
        if descriptor_path.is_file():
            try:
                descriptor = json.loads(descriptor_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pass
        plugins = {p.get("Name") for p in descriptor.get("Plugins", []) if p.get("Enabled")}
        exports = self.project / "Artifacts" / "BlenderExports"
        return {
            "project_exists": descriptor_path.is_file(),
            "project_path": str(descriptor_path),
            "engine_association": descriptor.get("EngineAssociation", "unknown"),
            "blender_executable": blender,
            "unreal_editor_cmd": editor,
            "unreal_build_tool": builder,
            "python_editor_plugins_enabled": {"PythonScriptPlugin", "EditorScriptingUtilities"}.issubset(plugins),
            "blender_project_exists": (exports / "Jarvis_Modular_City.blend").is_file(),
            "fbx_exists": (exports / "Jarvis_Modular_City.fbx").is_file(),
            "manifest_exists": (exports / "asset_manifest.json").is_file(),
            "artifacts_directory": str(self.artifacts),
            "connection": "local gateway process",
            "note": "Executable discovery is not proof that editor operations or builds have succeeded.",
        }

    def _inspect(self, subpath: str = "") -> dict[str, Any]:
        allowed = {"", "game/Unreal", "game/Unreal/Config", "game/Unreal/Source",
                   "game/Unreal/Content", "game/Unreal/Artifacts"}
        if subpath not in allowed:
            raise GatewayError("Requested project subpath is not in the inspection allowlist")
        base = (self.root / subpath).resolve() if subpath else self.root
        if not _inside(base, self.root) or not base.is_dir():
            raise GatewayError("Project directory does not exist")
        entries = []
        for path in sorted(base.rglob("*")):
            if len(entries) >= 300:
                break
            if any(part in {".git", "Binaries", "DerivedDataCache", "Intermediate", "Saved", "__pycache__"} for part in path.parts):
                continue
            try:
                rel = path.relative_to(self.root).as_posix()
                if path.is_file():
                    entries.append({"path": rel, "kind": "file", "bytes": path.stat().st_size})
                elif path.is_dir():
                    entries.append({"path": rel, "kind": "directory"})
            except OSError:
                continue
        return {"root": str(base), "entries": entries, "truncated": len(entries) >= 300}

    def _list_artifacts(self) -> dict[str, Any]:
        if not self.artifacts.exists():
            return {"directory": str(self.artifacts), "files": []}
        files = []
        for path in sorted(self.artifacts.rglob("*")):
            if path.is_file() and _inside(path, self.artifacts):
                try:
                    files.append({"path": path.relative_to(self.artifacts).as_posix(),
                                  "bytes": path.stat().st_size,
                                  "media_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream"})
                except OSError:
                    continue
            if len(files) >= 200:
                break
        return {"directory": str(self.artifacts), "files": files}

    def _read_artifact(self, relative: str) -> dict[str, Any]:
        candidate = (self.artifacts / relative).resolve()
        if not _inside(candidate, self.artifacts) or not candidate.is_file():
            raise GatewayError("Artifact not found or path is outside the artifact directory")
        size = candidate.stat().st_size
        media_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if media_type.startswith("image/"):
            if size > 12_000_000:
                raise GatewayError("Image artifact exceeds the 12 MB retrieval limit")
            return {"content": [{"type": "image", "data": base64.b64encode(candidate.read_bytes()).decode("ascii"),
                                 "mimeType": media_type},
                                {"type": "text", "text": f"Artifact: {candidate.name} ({size} bytes)"}]}
        if media_type.startswith("text/") or candidate.suffix.lower() in {".json", ".log", ".ini", ".uproject", ".md", ".txt"}:
            if size > MAX_TEXT_ARTIFACT:
                raise GatewayError("Text artifact exceeds the 256 KB retrieval limit")
            return {"content": [{"type": "text", "text": candidate.read_text(encoding="utf-8", errors="replace")}]}
        raise GatewayError("Only text and image artifacts can be read through this tool")

    def _render_preview(self) -> dict[str, Any]:
        sys.path.insert(0, str(self.root))
        try:
            from scripts.game_pipeline import find_blender
            blender = find_blender()
        except Exception as exc:
            raise GatewayError(f"Could not locate Blender: {exc}") from exc
        if not blender:
            raise GatewayError("Blender is not installed or BLENDER_EXECUTABLE is not configured")
        source = self.artifacts / "BlenderExports" / "Jarvis_Modular_City.blend"
        if not source.is_file():
            raise GatewayError("Generated Blender project not found. Run generate-assets first.")
        if not self.preview_script.is_file():
            raise GatewayError("Blender preview script is missing")
        output_dir = self.artifacts / "Inspection"
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / "Jarvis_Modular_City_Preview.png"
        try:
            completed = subprocess.run(
                [blender, "--background", str(source), "--python", str(self.preview_script),
                 "--", "--output", str(target)],
                cwd=self.root, capture_output=True, text=True, errors="replace",
                timeout=300, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise GatewayError("Blender preview render timed out after 300 seconds") from exc
        if completed.returncode != 0 or not target.is_file():
            output = ((completed.stdout or "") + (completed.stderr or ""))[-12000:]
            raise GatewayError("Blender preview failed: " + output)
        return {"status": "rendered", "artifact": "Inspection/Jarvis_Modular_City_Preview.png",
                "bytes": target.stat().st_size}

    def call(self, name: str, args: Any) -> dict[str, Any]:
        if not isinstance(args, dict):
            raise GatewayError("Tool arguments must be a JSON object")
        if name == "engine_status":
            if args: raise GatewayError("engine_status takes no arguments")
            return self._tool_result(self._status())
        if name == "inspect_project":
            if set(args) - {"subpath"}: raise GatewayError("Unexpected inspect_project argument")
            return self._tool_result(self._inspect(args.get("subpath", "")))
        if name == "run_pipeline":
            if set(args) != {"action"} or not isinstance(args.get("action"), str):
                raise GatewayError("run_pipeline requires exactly one action")
            return self._tool_result(self._pipeline(args["action"]))
        if name == "list_artifacts":
            if args: raise GatewayError("list_artifacts takes no arguments")
            return self._tool_result(self._list_artifacts())
        if name == "read_artifact":
            if set(args) != {"path"} or not isinstance(args.get("path"), str):
                raise GatewayError("read_artifact requires exactly one path")
            return self._read_artifact(args["path"])
        if name == "render_blender_preview":
            if args: raise GatewayError("render_blender_preview takes no arguments")
            return self._tool_result(self._render_preview())
        raise GatewayError(f"Unknown tool: {name}")

    def handle(self, message: Any) -> dict[str, Any] | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid JSON-RPC request"}}
        method = message.get("method")
        request_id = message.get("id")
        if not isinstance(method, str):
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32600, "message": "Missing method"}}
        notification = "id" not in message
        if method == "initialize":
            params = message.get("params") or {}
            version = params.get("protocolVersion", "2024-11-05") if isinstance(params, dict) else "2024-11-05"
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "jarvis-engine-gateway", "version": "0.1.0"},
                "instructions": "Jarvis local engine gateway. It exposes bounded project inspection, allowlisted build actions and generated artifacts. Never treat a queued task as executed work."
            }}
        if method == "notifications/initialized" or method.startswith("notifications/"):
            return None
        if method == "ping":
            return None if notification else {"jsonrpc": "2.0", "id": request_id, "result": {}}
        if method == "tools/list":
            return None if notification else {"jsonrpc": "2.0", "id": request_id, "result": {"tools": self.tools()}}
        if method == "tools/call":
            if notification:
                return None
            params = message.get("params")
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "Invalid tools/call parameters"}}
            try:
                result = self.call(params["name"], params.get("arguments", {}))
                return {"jsonrpc": "2.0", "id": request_id, "result": result}
            except (GatewayError, OSError, ValueError, TypeError) as exc:
                return {"jsonrpc": "2.0", "id": request_id, "result": {
                    "isError": True, "content": [{"type": "text", "text": str(exc)}]}}
        return None if notification else {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}


class Handler(BaseHTTPRequestHandler):
    server_version = "JarvisEngineGateway/0.1"
    protocol_version = "HTTP/1.1"

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        data = _json(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/health":
            self._send(200, {"status": "ok", "service": "jarvis-engine-gateway"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/mcp":
            self._send(404, {"error": "not found"})
            return
        gateway: EngineGateway = self.server.gateway  # type: ignore[attr-defined]
        auth = self.headers.get("Authorization", "")
        supplied = auth[7:] if auth.startswith("Bearer ") else ""
        if not gateway.authenticate(supplied):
            self._send(401, {"error": "unauthorized"})
            return
        if not gateway.origin_allowed(self.headers.get("Origin")):
            self._send(403, {"error": "origin not allowed"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send(400, {"error": "invalid content length"})
            return
        if length < 1 or length > MAX_BODY:
            self._send(413, {"error": "request body must be between 1 byte and 1 MB"})
            return
        try:
            message = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400, {"error": "invalid JSON"})
            return
        response = gateway.handle(message)
        if response is None:
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self._send(200, response)

    def log_message(self, fmt: str, *args: Any) -> None:
        # Avoid writing request headers or tokens to logs.
        sys.stderr.write("Jarvis MCP gateway: " + (fmt % args) + "\n")


class GatewayHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.environ.get("JARVIS_MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("JARVIS_MCP_PORT", "8765")))
    args = parser.parse_args(argv)
    token = os.environ.get("JARVIS_MCP_TOKEN", "")
    if len(token) < 32:
        print("ERROR: set JARVIS_MCP_TOKEN to a random secret of at least 32 characters.", file=sys.stderr)
        return 2
    if args.host not in {"127.0.0.1", "::1", "localhost"}:
        print("ERROR: gateway must bind to loopback only; use a private tunnel for remote access.", file=sys.stderr)
        return 2
    server = GatewayHTTPServer((args.host, args.port), Handler)
    server.gateway = EngineGateway(token=token)  # type: ignore[attr-defined]
    print(f"Jarvis engine MCP gateway listening on http://{args.host}:{args.port}/mcp", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
