#!/usr/bin/env python3
"""Opt-in end-to-end smoke test against an already-running local Ollama instance.

This creates a temporary SQLite queue and artifact workspace, sends one tiny
task to the configured local model, and verifies that the result and file can
be retrieved. It does not call a hosted API or modify the repository.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.local_queue import LocalTaskQueue


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b"))
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_URL", "http://localhost:11434"))
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 900:
        parser.error("--timeout must be between 1 and 900 seconds")

    with tempfile.TemporaryDirectory(prefix="jarvis-ollama-smoke-") as temporary:
        root = Path(temporary)
        queue = LocalTaskQueue(root / "smoke.sqlite3")
        task_id = queue.enqueue(
            "Ollama integration smoke test",
            {
                "team_id": "qa",
                "required_deliverables": ["OLLAMA_SMOKE_TEST.md"],
            },
        )
        backend = OllamaBackend(args.ollama_url, args.model, args.timeout)
        try:
            process_one(
                queue, backend, "ollama-smoke-test",
                workspace=root / "artifacts",
            )
        except KeyboardInterrupt:
            print("Smoke test interrupted; temporary task state will be discarded.", file=sys.stderr)
            return 130

        task = queue.get_task(task_id)
        if task is None or task["status"] != "completed":
            print(json.dumps({
                "status": "failed",
                "task_id": task_id,
                "task_status": task.get("status") if task else "missing",
                "error": task.get("error") if task else "task not found",
            }, indent=2))
            return 1
        artifact = root / "artifacts" / "qa" / "OLLAMA_SMOKE_TEST.md"
        if not artifact.is_file() or artifact.stat().st_size == 0:
            print("Task completed but the required artifact is missing or empty.", file=sys.stderr)
            return 1
        print(json.dumps({
            "status": "passed",
            "task_id": task_id,
            "model": args.model,
            "result": task["result"],
            "artifact_verified": "OLLAMA_SMOKE_TEST.md",
        }, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
