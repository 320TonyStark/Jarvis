#!/usr/bin/env python3
"""Run a V1.2-specific local-model, MCP, memory, and content-policy acceptance."""
from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path
from typing import Any

from intelligence.content_policy import CONTENT_POLICY_VERSION
from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.doctor import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, run_checks
from orchestration.local_queue import LocalTaskQueue
from scripts.v1_acceptance import mcp_tool

ROOT = Path(__file__).resolve().parents[1]


class CapturingBackend:
    """Capture the exact bounded prompt while delegating generation to Ollama."""

    def __init__(self, backend: Any):
        self.backend = backend
        self.model = getattr(backend, "model", "unknown")
        self.prompt = ""

    def generate(self, prompt: str) -> str:
        self.prompt = prompt
        return self.backend.generate(prompt)

    def close(self) -> None:
        close = getattr(self.backend, "close", None)
        if close:
            close()


def run_acceptance(model: str, ollama_url: str, timeout: int) -> dict[str, Any]:
    readiness = run_checks(model=model, ollama_url=ollama_url)
    if readiness.get("status") != "ready":
        raise RuntimeError("Readiness checks failed: " + json.dumps(readiness.get("checks", [])))

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="jarvis-v1-2-") as temporary:
        root = Path(temporary)
        database = root / "acceptance.sqlite3"
        workspace = root / "artifacts"
        queue = LocalTaskQueue(database)

        queued = mcp_tool(database, "submit_task", {
            "title": "V1.2 cancellation acceptance probe",
            "payload": {"team_id": "qa", "brief": "This queued task is only a cancellation probe."},
        })
        cancelled_id = queued.get("task_id")
        if not isinstance(cancelled_id, str) or queued.get("status") != "queued":
            raise RuntimeError("MCP did not queue the cancellation probe")
        cancelled = mcp_tool(database, "cancel_task", {
            "task_id": cancelled_id,
            "reason": "V1.2 acceptance verifies MCP cancellation before worker execution",
        })
        cancelled_task = queue.get_task(cancelled_id)
        if cancelled.get("status") != "cancelled" or not cancelled_task or cancelled_task["status"] != "cancelled":
            raise RuntimeError("MCP cancellation did not leave the probe task cancelled")
        if queue.claim("v1-2-cancel-probe-worker") is not None:
            raise RuntimeError("A cancelled task was unexpectedly claimable")

        submitted = mcp_tool(database, "submit_task", {
            "title": "V1.2 real-model smoke test for shared memory and content policy",
            "payload": {
                "team_id": "qa",
                "context_files": ["V1_2_RELEASE_PLAN.md", "HYBRID_INTELLIGENCE.md"],
                "include_shared_memory": True,
                "required_deliverables": ["V1_2_SMOKE_TEST.md"],
                "brief": (
                    "Write V1_2_SMOKE_TEST.md as a concise, factual report of this V1.2 "
                    "real-model worker run. Identify the current content policy version "
                    "from supplied project context. State that this report verifies only "
                    "the local model, MCP queue/cancel/get path, shared-memory retrieval, "
                    "artifact persistence, and content-rating metadata. Do not claim "
                    "Chromebook installation, multimodal analyzer acceptance, human playtests, "
                    "performance benchmarks, or deployment."
                ),
            },
        })
        task_id = submitted.get("task_id")
        if not isinstance(task_id, str) or submitted.get("status") != "queued":
            raise RuntimeError("MCP task submission did not return a queued task ID")

        inner = OllamaBackend(ollama_url, model, timeout=timeout)
        backend = CapturingBackend(inner)
        try:
            processed = process_one(
                queue, backend, "jarvis-v1-2-acceptance",
                workspace=workspace, project_root=ROOT,
            )
            task = queue.get_task(task_id)
            if not processed or task is None or task["status"] != "completed":
                detail = task.get("error") if task else "task record missing"
                raise RuntimeError("V1.2 real-model task did not complete: " + str(detail))

            retrieved = mcp_tool(database, "get_task", {"task_id": task_id})
            result = retrieved.get("result")
            if retrieved.get("status") != "completed" or not isinstance(result, dict):
                raise RuntimeError("MCP could not retrieve the completed V1.2 task")
            if result.get("model") != model:
                raise RuntimeError("Completed task did not record the selected model")

            marker = "TASK DATA (JSON):\n"
            if marker not in backend.prompt:
                raise RuntimeError("Captured worker prompt did not contain task data")
            prompt_data = json.loads(backend.prompt.split(marker, 1)[1])
            shared_memory = prompt_data.get("shared_memory")
            if not isinstance(shared_memory, str) or "shared-memory/" not in shared_memory:
                raise RuntimeError("Relevant shared memory was not included in the worker prompt")

            artifact = workspace / "qa" / "V1_2_SMOKE_TEST.md"
            rating_file = workspace / "qa" / "CONTENT_RATING.json"
            if not artifact.is_file() or artifact.stat().st_size == 0:
                raise RuntimeError("Required V1.2 acceptance artifact was not persisted")
            if not rating_file.is_file():
                raise RuntimeError("Content-rating metadata was not persisted")
            rating = json.loads(rating_file.read_text(encoding="utf-8"))
            if rating.get("policy_version") != CONTENT_POLICY_VERSION:
                raise RuntimeError("Artifact rating metadata does not match the current content policy")

            memory_sources = sorted({
                line.split(" — ", 1)[0].removeprefix("Source: ")
                for line in shared_memory.splitlines() if line.startswith("Source: ")
            })
            return {
                "status": "passed",
                "model": model,
                "content_policy_version": CONTENT_POLICY_VERSION,
                "mcp_transport": "stdio",
                "cancelled_probe_task_id": cancelled_id,
                "completed_task_id": task_id,
                "worker_backend": result.get("backend"),
                "memory_sources": memory_sources,
                "artifact": "qa/V1_2_SMOKE_TEST.md",
                "artifact_bytes": artifact.stat().st_size,
                "rating": rating.get("recommended_rating"),
                "elapsed_seconds": round(time.monotonic() - started, 2),
                "verified_scope": [
                    "MCP stdio submitted, cancelled, and retrieved tasks",
                    "cancelled work was not claimable",
                    "real local Ollama model completed a worker task",
                    "configured project-root shared memory was included in the prompt",
                    "artifact files and V1.2 content-rating metadata were persisted",
                ],
                "not_verified": [
                    "Chromebook PWA installation and WebGPU acceptance",
                    "Linux clean-install and upgrade acceptance",
                    "image/audio/video analyzer acceptance",
                    "human playtesting or target-device performance",
                    "production deployment",
                ],
            }
        finally:
            backend.close()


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
