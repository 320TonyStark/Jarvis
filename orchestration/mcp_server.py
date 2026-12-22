#!/usr/bin/env python3
"""Dependency-free MCP stdio server for Jarvis task orchestration and engine tools.

Run with:
    python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3

The server implements newline-delimited JSON-RPC for MCP stdio. Queue operations
remain backed by SQLite. Engine tools invoke only fixed, bounded repository
pipeline commands; no arbitrary shell or caller-selected filesystem paths exist.
Keep this process and its database on a trusted local machine.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from orchestration.local_queue import LocalTaskQueue, QueueError

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "jarvis-engine-bridge", "version": "1.1.0"}
MAX_LINE_BYTES = 1_000_000
MAX_PAYLOAD_BYTES = 40_000
MAX_LIST_ITEMS = 100


class MCPProtocolError(ValueError):
    """Invalid JSON-RPC or MCP request."""


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _finite_float(value: str) -> float:
    """Parse a JSON number and reject overflow to non-standard Infinity."""
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON numbers are not permitted")
    return number


def _reject_json_constant(value: str) -> None:
    """Reject JavaScript-style NaN/Infinity tokens, which JSON does not allow."""
    raise ValueError(f"Invalid JSON numeric constant: {value}")


class JarvisMCPServer:
    """Handle MCP JSON-RPC messages against an existing LocalTaskQueue."""

    def __init__(self, queue: LocalTaskQueue):
        self.queue = queue
        self.initialized = False
        self.project_root = Path(__file__).resolve().parents[1]
        self.pipeline = self.project_root / 'scripts' / 'game_pipeline.py'

    @staticmethod
    def _response(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    @staticmethod
    def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": code, "message": message},
        }

    def handle(self, message: Any) -> dict[str, Any] | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return self._error(None, -32600, "Invalid JSON-RPC request")
        method = message.get("method")
        if not isinstance(method, str):
            return self._error(message.get("id"), -32600, "Missing method")
        request_id = message.get("id")
        is_notification = "id" not in message

        if method == "notifications/initialized":
            self.initialized = True
            return None
        if method == "notifications/cancelled":
            return None
        if method == "ping":
            return self._response(request_id, {}) if not is_notification else None
        if method == "initialize":
            params = message.get("params", {})
            if not isinstance(params, dict):
                return self._error(request_id, -32602, "initialize params must be an object")
            requested = params.get("protocolVersion", PROTOCOL_VERSION)
            version = requested if requested == PROTOCOL_VERSION else PROTOCOL_VERSION
            return self._response(request_id, {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": (
                    "Jarvis task queue plus bounded local Unreal/Blender pipeline. "
                    "Engine tools call only fixed game_pipeline.py subcommands; "
                    "they do not expose arbitrary shell execution or arbitrary file paths."
                ),
            })
        if method == "tools/list":
            params = message.get("params", {})
            if not isinstance(params, dict):
                return self._error(request_id, -32602, "tools/list params must be an object")
            return self._response(request_id, {"tools": self._tool_definitions()})
        if method == "tools/call":
            if is_notification:
                return None
            params = message.get("params", {})
            if not isinstance(params, dict):
                return self._error(request_id, -32602, "tools/call params must be an object")
            name = params.get("name")
            if not isinstance(name, str) or not name:
                return self._error(request_id, -32602, "tools/call name must be a non-empty string")
            # Do not coerce falsey non-object values such as [] and "" to {}.
            arguments = params.get("arguments", {})
            try:
                result = self._call_tool(name, arguments)
                return self._response(request_id, result)
            except (QueueError, ValueError, TypeError) as exc:
                return self._response(request_id, {
                    "content": [{"type": "text", "text": str(exc)}],
                    "isError": True,
                })
        if method.startswith("notifications/"):
            return None
        if is_notification:
            return None
        return self._error(request_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _tool_definitions() -> list[dict[str, Any]]:
        return [
            {
                "name": "submit_task",
                "description": (
                    "Add a task to the shared Jarvis SQLite queue. This only queues "
                    "work; a separately running worker must process it."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "minLength": 1, "maxLength": 200},
                        "payload": {"type": "object", "default": {}},
                        "dedupe_key": {"type": "string", "maxLength": 200},
                    },
                    "required": ["title"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "list_tasks",
                "description": "List the latest Jarvis queue tasks (up to 100).",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
            {
                "name": "get_task",
                "description": "Get one task by ID, including status, result, and error.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"task_id": {"type": "string", "minLength": 1, "maxLength": 80}},
                    "required": ["task_id"],
                    "additionalProperties": False,
                },
            },

            {
                "name": "engine_doctor",
                "description": "Check local Unreal Engine, Blender, project plugins, and generated asset readiness.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "generate_city_assets",
                "description": "Run the fixed Blender city asset generator and return its bounded log.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "import_city_assets",
                "description": "Import generated city FBX into the configured Unreal project.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "build_unreal_editor",
                "description": "Build the configured Unreal editor target using the repository pipeline.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "inspect_engine_project",
                "description": "Inspect Unreal project configuration and generated city artifact inventory.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "read_city_manifest",
                "description": "Read generated city asset_manifest.json, limited to 1 MB.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },

            {
                "name": "get_city_preview",
                "description": "Return the latest Blender city preview render as an MCP image.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "inspect_unreal_editor",
                "description": "Run UnrealEditor-Cmd to inspect the project level and write a machine-readable actor inventory.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "read_editor_inspection",
                "description": "Read the latest Unreal Editor level and actor inventory JSON report.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "get_unreal_preview",
                "description": "Return the latest interactive Unreal Editor viewport screenshot as an MCP image, if one has been captured.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "cancel_task",
                "description": "Cancel a queued or leased task and revoke its active worker lease. Completed, failed, or already-cancelled tasks cannot be cancelled.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "minLength": 1, "maxLength": 80},
                        "reason": {"type": "string", "minLength": 1, "maxLength": 2000},
                    },
                    "required": ["task_id", "reason"],
                    "additionalProperties": False,
                },
            },
        ]

    def _call_tool(self, name: Any, arguments: Any) -> dict[str, Any]:
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object")

        engine_commands = {
            "engine_doctor": ("doctor", 45),
            "generate_city_assets": ("generate-assets", 1200),
            "import_city_assets": ("import-assets", 1800),
            "build_unreal_editor": ("build", 2400),
            "inspect_unreal_editor": ("inspect-editor", 180),
        }
        if name in engine_commands:
            if arguments:
                raise ValueError(f"{name} takes no arguments")
            command, timeout = engine_commands[name]
            if not self.pipeline.is_file():
                raise ValueError("scripts/game_pipeline.py is missing from the Jarvis project")
            try:
                completed = subprocess.run(
                    [sys.executable, str(self.pipeline), command],
                    cwd=self.project_root,
                    env={**os.environ, "PYTHONUNBUFFERED": "1"},
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f"{command} timed out after {timeout} seconds") from exc
            except OSError as exc:
                raise ValueError(f"Could not start {command}: {exc}") from exc
            payload = {
                "operation": command,
                "success": completed.returncode == 0,
                "return_code": completed.returncode,
                "log": (completed.stdout or "")[-24000:],
            }
            return {"content": [{"type": "text", "text": _json_text(payload)}],
                    "isError": completed.returncode != 0}

        if name == "inspect_engine_project":
            if arguments:
                raise ValueError("inspect_engine_project takes no arguments")
            project = self.project_root / "game" / "Unreal" / "EpicGame.uproject"
            export_dir = self.project_root / "game" / "Unreal" / "Artifacts" / "BlenderExports"
            report = {"project_exists": project.is_file(), "artifacts": []}
            if project.is_file():
                try:
                    descriptor = json.loads(project.read_text(encoding="utf-8"))
                    report["engine_association"] = descriptor.get("EngineAssociation", "unknown")
                    report["enabled_plugins"] = [
                        item.get("Name") for item in descriptor.get("Plugins", [])
                        if item.get("Enabled")
                    ]
                except (OSError, ValueError):
                    report["descriptor_error"] = "Could not parse project descriptor"
            if export_dir.is_dir():
                report["artifacts"] = [
                    {"name": item.name, "bytes": item.stat().st_size}
                    for item in sorted(export_dir.iterdir()) if item.is_file()
                ]
            return {"content": [{"type": "text", "text": _json_text(report)}]}


        if name == "get_city_preview":
            if arguments:
                raise ValueError("get_city_preview takes no arguments")
            base = (self.project_root / "game" / "Unreal" / "Artifacts" /
                    "BlenderExports").resolve()
            preview = (base / "Jarvis_Modular_City_Preview.png").resolve()
            if base not in preview.parents or not preview.is_file():
                raise ValueError("City preview not found; run generate_city_assets first")
            if preview.stat().st_size > 10_000_000:
                raise ValueError("City preview exceeds the 10 MB image limit")
            encoded = base64.b64encode(preview.read_bytes()).decode("ascii")
            return {"content": [{"type": "image", "data": encoded, "mimeType": "image/png"}]}


        if name == "read_editor_inspection":
            if arguments:
                raise ValueError("read_editor_inspection takes no arguments")
            report_path = (self.project_root / "game" / "Unreal" / "Artifacts" /
                           "UnrealEditor" / "editor_inspection.json").resolve()
            allowed = (self.project_root / "game" / "Unreal" / "Artifacts" / "UnrealEditor").resolve()
            if allowed not in report_path.parents or not report_path.is_file():
                raise ValueError("Unreal Editor inspection report not found; run inspect_unreal_editor first")
            if report_path.stat().st_size > 2_000_000:
                raise ValueError("Unreal Editor inspection report exceeds 2 MB")
            report = json.loads(report_path.read_text(encoding="utf-8"))
            return {"content": [{"type": "text", "text": _json_text(report)}]}

        if name == "get_unreal_preview":
            if arguments:
                raise ValueError("get_unreal_preview takes no arguments")
            base = (self.project_root / "game" / "Unreal" / "Artifacts" /
                    "UnrealEditor").resolve()
            preview = (base / "Unreal_Editor_Preview.png").resolve()
            if base not in preview.parents or not preview.is_file():
                raise ValueError(
                    "Unreal Editor preview not found; open the project in the interactive editor "
                    "and run game/Unreal/Scripts/capture_editor_preview.py"
                )
            if preview.stat().st_size > 10_000_000:
                raise ValueError("Unreal Editor preview exceeds the 10 MB image limit")
            encoded = base64.b64encode(preview.read_bytes()).decode("ascii")
            return {"content": [{"type": "image", "data": encoded, "mimeType": "image/png"}]}

        if name == "read_city_manifest":
            if arguments:
                raise ValueError("read_city_manifest takes no arguments")
            base = (self.project_root / "game" / "Unreal" / "Artifacts" /
                    "BlenderExports").resolve()
            manifest = (base / "asset_manifest.json").resolve()
            if base not in manifest.parents or not manifest.is_file():
                raise ValueError("Generated city manifest not found; run generate_city_assets first")
            if manifest.stat().st_size > 1_000_000:
                raise ValueError("City manifest exceeds 1 MB limit")
            data = json.loads(manifest.read_text(encoding="utf-8"))
            return {"content": [{"type": "text", "text": _json_text(data)}]}

        if name == "submit_task":
            allowed = {"title", "payload", "dedupe_key"}
            if set(arguments) - allowed:
                raise ValueError("Unexpected submit_task argument")
            title = arguments.get("title")
            payload = arguments.get("payload", {})
            dedupe_key = arguments.get("dedupe_key")
            if not isinstance(title, str) or not title.strip() or len(title) > 200:
                raise ValueError("title must contain 1–200 characters")
            if not isinstance(payload, dict):
                raise ValueError("payload must be a JSON object")
            if len(_json_text(payload).encode("utf-8")) > MAX_PAYLOAD_BYTES:
                raise ValueError("payload exceeds 40 KB")
            if dedupe_key is not None and not isinstance(dedupe_key, str):
                raise ValueError("dedupe_key must be text")
            task_id = self.queue.enqueue(title, payload, dedupe_key=dedupe_key)
            return {"content": [{"type": "text", "text": _json_text({
                "task_id": task_id, "status": "queued"
            })}]}

        if name == "list_tasks":
            if arguments:
                raise ValueError("list_tasks takes no arguments")
            tasks = self.queue.list_tasks()
            # Newest tasks are most useful to callers; keep responses bounded.
            tasks = list(reversed(tasks[-MAX_LIST_ITEMS:]))
            return {"content": [{"type": "text", "text": _json_text(tasks)}]}

        if name == "get_task":
            if set(arguments) != {"task_id"}:
                raise ValueError("get_task requires only task_id")
            task_id = arguments.get("task_id")
            if not isinstance(task_id, str) or not task_id.strip() or len(task_id) > 80:
                raise ValueError("task_id must contain 1–80 characters")
            task = self.queue.get_task(task_id)
            if task is None:
                raise ValueError("Task not found")
            return {"content": [{"type": "text", "text": _json_text(task)}]}

        if name == "cancel_task":
            if set(arguments) != {"task_id", "reason"}:
                raise ValueError("cancel_task requires only task_id and reason")
            task_id = arguments.get("task_id")
            reason = arguments.get("reason")
            if not isinstance(task_id, str) or not task_id.strip() or len(task_id) > 80:
                raise ValueError("task_id must contain 1–80 characters")
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
                raise ValueError("reason must contain 1–2000 characters")
            self.queue.cancel(task_id, "mcp_client", reason)
            return {"content": [{"type": "text", "text": _json_text({
                "task_id": task_id, "status": "cancelled"
            })}]}

        raise ValueError(f"Unknown tool: {name}")


def serve(server: JarvisMCPServer, stdin: Any = sys.stdin, stdout: Any = sys.stdout) -> int:
    """Read one JSON-RPC message per line and write one response per request."""
    while True:
        raw = stdin.buffer.readline(MAX_LINE_BYTES + 1) if hasattr(stdin, "buffer") else stdin.readline(MAX_LINE_BYTES + 1)
        if not raw:
            return 0
        if len(raw) > MAX_LINE_BYTES:
            # A line is consumed only up to the limit; stop rather than risk
            # interpreting its remainder as a second JSON-RPC message.
            print(_json_text(server._error(None, -32700, "Message exceeds 1 MB")), file=stdout)
            return 2
        try:
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            message = json.loads(
                raw, parse_float=_finite_float, parse_constant=_reject_json_constant
            )
            response = server.handle(message)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            response = server._error(None, -32700, "Parse error")
        if response is not None:
            print(_json_text(response), file=stdout, flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="orchestration/local_tasks.sqlite3",
                        help="SQLite database shared with orchestration/ai_worker.py")
    args = parser.parse_args(argv)
    try:
        queue = LocalTaskQueue(args.db)
    except Exception as exc:
        print(f"MCP server startup failed: {type(exc).__name__}: {str(exc)[:300]}",
              file=sys.stderr)
        return 2
    return serve(JarvisMCPServer(queue))


if __name__ == "__main__":
    raise SystemExit(main())
