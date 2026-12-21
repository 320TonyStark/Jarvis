#!/usr/bin/env python3
"""Run the V1 acceptance path with a real local Ollama model and MCP stdio."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from orchestration.ai_worker import OllamaBackend
from orchestration.ai_worker import process_one
from orchestration.doctor import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, run_checks
from orchestration.local_queue import LocalTaskQueue


def mcp_tool(database: Path, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    messages = [
        {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "jarvis-v1-acceptance", "version": "1.0"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
    ]
    command = [
        sys.executable, "-m", "orchestration.mcp_server",
        "--db", str(database),
    ]
    completed = subprocess.run(
        command,
        input="\n".join(json.dumps(item) for item in messages) + "\n",
        capture_output=True, text=True, timeout=20, check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            "MCP stdio server exited unsuccessfully: " + completed.stderr[-1000:]
        )
    responses = []
    for line in completed.stdout.splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError("MCP server emitted non-JSON output") from exc
        if "id" in item:
            responses.append(item)
    if len(responses) != 3 or any("error" in item for item in responses):
        raise RuntimeError(
            "MCP request failed: " + json.dumps(responses[-1:] or completed.stderr[-500:])
        )
    initialize = responses[0].get("result", {})
    if initialize.get("protocolVersion") != "2024-11-05":
        raise RuntimeError("MCP initialization did not negotiate the expected protocol")
    if "tools" not in initialize.get("capabilities", {}):
        raise RuntimeError("MCP server did not advertise tool capability")
    listed = responses[1].get("result", {}).get("tools", [])
    if name not in {item.get("name") for item in listed if isinstance(item, dict)}:
        raise RuntimeError("MCP tools/list did not advertise " + name)
    result = responses[-1].get("result")
    if not isinstance(result, dict) or result.get("isError"):
        detail = result.get("content", []) if isinstance(result, dict) else result
        raise RuntimeError("MCP tool returned an error: " + str(detail)[:500])
    content = result.get("content", [])
    if not content or not isinstance(content[0], dict):
        raise RuntimeError("MCP tool returned no text result")
    try:
        payload = json.loads(content[0].get("text", ""))
    except json.JSONDecodeError as exc:
        raise RuntimeError("MCP tool returned invalid JSON text") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("MCP tool result must be a JSON object")
    return payload


def run_acceptance(model: str, ollama_url: str, timeout: int) -> dict[str, Any]:
    readiness = run_checks(model=model, ollama_url=ollama_url)
    if readiness["status"] != "ready":
        raise RuntimeError("Readiness checks failed: " + json.dumps(readiness["checks"]))

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="jarvis-v1-") as temporary:
        root = Path(temporary)
        database = root / "acceptance.sqlite3"
        workspace = root / "artifacts"
        queue = LocalTaskQueue(database)

        submitted = mcp_tool(database, "submit_task", {
            "title": "Create the Jarvis V1 real-model acceptance artifact",
            "payload": {
                "team_id": "qa",
                "context_files": ["V1_RELEASE_PLAN.md"],
                "required_deliverables": ["V1_SMOKE_TEST.md"],
                "brief": (
                    "Write V1_SMOKE_TEST.md as a concise, factual acceptance artifact. "
                    "Describe this as a real-model smoke test, but do not claim any "
                    "additional tests, gameplay, benchmarking, or deployment."
                ),
            },
        })
        task_id = submitted.get("task_id")
        if not isinstance(task_id, str) or submitted.get("status") != "queued":
            raise RuntimeError("MCP task submission did not return a queued task ID")

        backend = OllamaBackend(ollama_url, model, timeout=timeout)
        processed = process_one(
            queue, backend, "jarvis-v1-acceptance", workspace=workspace,
        )
        task = queue.get_task(task_id)
        if not processed or task is None or task["status"] != "completed":
            detail = task.get("error") if task else "task record missing"
            raise RuntimeError("Real-model worker task did not complete: " + str(detail))

        retrieved = mcp_tool(database, "get_task", {"task_id": task_id})
        if retrieved.get("status") != "completed":
            raise RuntimeError("MCP could not retrieve the completed task")
        result = retrieved.get("result")
        if not isinstance(result, dict) or result.get("model") != model:
            raise RuntimeError("Completed result did not record the selected real model")

        artifact = workspace / "qa" / "V1_SMOKE_TEST.md"
        if not artifact.is_file() or artifact.stat().st_size == 0:
            raise RuntimeError("Required acceptance artifact was not written")
        return {
            "status": "passed",
            "model": model,
            "task_id": task_id,
            "mcp_transport": "stdio",
            "worker_backend": result.get("backend"),
            "artifact": "qa/V1_SMOKE_TEST.md",
            "artifact_bytes": artifact.stat().st_size,
            "elapsed_seconds": round(time.monotonic() - started, 2),
            "scope": [
                "real Ollama model responded",
                "MCP stdio submitted the task",
                "worker completed and saved the artifact",
                "MCP stdio retrieved the completed result",
            ],
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 900:
        parser.error("--timeout must be between 1 and 900 seconds")
    try:
        report = run_acceptance(args.model, args.ollama_url, args.timeout)
    except Exception as exc:
        print(json.dumps({
            "status": "failed",
            "error": f"{type(exc).__name__}: {str(exc)[:1000]}",
        }, sort_keys=True))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
