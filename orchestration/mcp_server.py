#!/usr/bin/env python3
"""Dependency-free MCP stdio server for the Jarvis SQLite task queue.

Run with:
    python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3

The server implements the newline-delimited JSON-RPC transport used by MCP stdio.
It exposes queue operations only; it cannot execute commands, edit files, or access
GitHub. Keep this process and its database on a trusted local machine.
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

from orchestration.local_queue import LocalTaskQueue, QueueError
from orchestration.multi_agent import MultiAgentCoordinator, CoordinationError

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "jarvis-task-queue", "version": "1.0.0"}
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

    def __init__(self, queue: LocalTaskQueue, repo_root: str | Path | None = None):
        self.queue = queue
        self.initialized = False
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[1]
        self._coordinator: MultiAgentCoordinator | None = None

    def _get_coordinator(self) -> MultiAgentCoordinator:
        if self._coordinator is None:
            self._coordinator = MultiAgentCoordinator(self.repo_root)
        return self._coordinator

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
                    "Jarvis local queue and isolated multi-agent workspace bridge. "
                    "Queue submissions require a separately running worker. Agent workspaces "
                    "use isolated Git branches and bounded file operations limited to reserved "
                    "paths. This server exposes no shell, does not execute generated code, "
                    "and never pushes or merges branches. Review and validate changes before integration."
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
            except (QueueError, CoordinationError, ValueError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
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
                "name": "list_agent_workspaces",
                "description": "List shared agent workspace assignments and ownership scopes without exposing file contents.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "enum": ["active", "released", "all"], "default": "active"},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}
                    },
                    "additionalProperties": False
                }
            },
            {
                "name": "create_agent_workspace",
                "description": (
                    "Create a dedicated Git branch and worktree for one AI agent, "
                    "reserving exclusive repository-relative path scopes. Refuses overlaps."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "agent_id": {"type": "string", "minLength": 1, "maxLength": 40},
                        "task_id": {"type": "string", "minLength": 1, "maxLength": 40},
                        "owned_paths": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 30},
                        "base_ref": {"type": "string", "default": "HEAD"}
                    },
                    "required": ["agent_id", "task_id", "owned_paths"],
                    "additionalProperties": False
                }
            },
            {
                "name": "validate_agent_workspace",
                "description": "Check every changed and untracked file in an agent worktree against its reserved path scopes.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"task_id": {"type": "string", "minLength": 1, "maxLength": 40}},
                    "required": ["task_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "list_agent_workspace_files",
                "description": "List file paths inside the agent's reserved worktree scopes without exposing file contents.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "minLength": 1, "maxLength": 40},
                        "path_prefix": {"type": "string", "maxLength": 240},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 100}
                    },
                    "required": ["task_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "read_agent_workspace_file",
                "description": "Read one UTF-8 text file inside the agent's reserved paths and isolated worktree.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "minLength": 1, "maxLength": 40},
                        "path": {"type": "string", "minLength": 1, "maxLength": 240}
                    },
                    "required": ["task_id", "path"],
                    "additionalProperties": False
                }
            },
            {
                "name": "write_agent_workspace_files",
                "description": "Write up to 12 bounded UTF-8 text files only inside the agent's exclusive reserved paths. Changes remain uncommitted and are never merged.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "minLength": 1, "maxLength": 40},
                        "files": {
                            "type": "array", "minItems": 1, "maxItems": 12,
                            "items": {
                                "type": "object",
                                "properties": {
                                    "path": {"type": "string", "minLength": 1, "maxLength": 240},
                                    "content": {"type": "string", "minLength": 1, "maxLength": 40000}
                                },
                                "required": ["path", "content"],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": ["task_id", "files"],
                    "additionalProperties": False
                }
            },
            {
                "name": "get_agent_workspace_diff",
                "description": "Get the bounded Git diff and file-scope validation report for an agent's uncommitted work.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"task_id": {"type": "string", "minLength": 1, "maxLength": 40}},
                    "required": ["task_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "release_agent_workspace",
                "description": "Release an agent's active file-scope reservation after review/integration. Does not delete its worktree or merge its branch.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"task_id": {"type": "string", "minLength": 1, "maxLength": 40}},
                    "required": ["task_id"],
                    "additionalProperties": False
                }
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

        if name == "list_agent_workspaces":
            if set(arguments) - {"status", "limit"}:
                raise ValueError("list_agent_workspaces accepts only status and limit")
            result = self._get_coordinator().list_assignments(
                arguments.get("status", "active"), arguments.get("limit", 50)
            )
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "create_agent_workspace":
            allowed = {"agent_id", "task_id", "owned_paths", "base_ref"}
            if set(arguments) - allowed or not {"agent_id", "task_id", "owned_paths"} <= set(arguments):
                raise ValueError("create_agent_workspace requires agent_id, task_id, owned_paths, and optional base_ref")
            if not isinstance(arguments["owned_paths"], list) or any(not isinstance(p, str) for p in arguments["owned_paths"]):
                raise ValueError("owned_paths must be a list of strings")
            result = self._get_coordinator().create(
                arguments["agent_id"], arguments["task_id"], arguments["owned_paths"],
                arguments.get("base_ref", "HEAD")
            )
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "validate_agent_workspace":
            if set(arguments) != {"task_id"} or not isinstance(arguments.get("task_id"), str):
                raise ValueError("validate_agent_workspace requires only task_id")
            result = self._get_coordinator().validate(arguments["task_id"])
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "list_agent_workspace_files":
            if set(arguments) - {"task_id", "path_prefix", "limit"} or "task_id" not in arguments:
                raise ValueError("list_agent_workspace_files requires task_id and optional path_prefix/limit")
            result = self._get_coordinator().list_files(
                arguments["task_id"], arguments.get("path_prefix"), arguments.get("limit", 100)
            )
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "read_agent_workspace_file":
            if set(arguments) != {"task_id", "path"}:
                raise ValueError("read_agent_workspace_file requires task_id and path")
            result = self._get_coordinator().read_file(arguments["task_id"], arguments["path"])
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "write_agent_workspace_files":
            if set(arguments) != {"task_id", "files"} or not isinstance(arguments.get("files"), list):
                raise ValueError("write_agent_workspace_files requires task_id and a files list")
            result = self._get_coordinator().write_files(arguments["task_id"], arguments["files"])
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "get_agent_workspace_diff":
            if set(arguments) != {"task_id"}:
                raise ValueError("get_agent_workspace_diff requires only task_id")
            result = self._get_coordinator().diff(arguments["task_id"])
            return {"content": [{"type": "text", "text": _json_text(result)}]}

        if name == "release_agent_workspace":
            if set(arguments) != {"task_id"} or not isinstance(arguments.get("task_id"), str):
                raise ValueError("release_agent_workspace requires only task_id")
            self._get_coordinator().release(arguments["task_id"])
            return {"content": [{"type": "text", "text": _json_text({"task_id": arguments["task_id"], "status": "released"})}]}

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
