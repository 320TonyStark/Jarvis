#!/usr/bin/env python3
"""Run four studio specialists followed by their lead using the free local model."""
from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.agent_workforce import (
    DEFAULT_REGISTRY, enqueue_lead_synthesis, enqueue_specialist_tasks,
    load_registry, write_activity_snapshot,
)
from orchestration.local_queue import LocalTaskQueue


def run_monitored_task(queue, task_id: str, agent_id: str, backend, worker: str,
                       workspace: Path, status_path: Path) -> bool:
    stop = threading.Event()

    def monitor() -> None:
        while not stop.wait(2):
            record = next((item for item in queue.list_tasks() if item["id"] == task_id), None)
            active = agent_id if record and record["status"] == "leased" else None
            write_activity_snapshot(queue, status_path, active)

    watcher = threading.Thread(target=monitor, daemon=True)
    watcher.start()
    try:
        return process_one(queue, backend, worker, workspace=workspace, lease_seconds=1200)
    finally:
        stop.set()
        watcher.join(timeout=3)
        write_activity_snapshot(queue, status_path)


def run_studio(studio: str, db: str, workspace: str, ollama_url: str,
               model: str, timeout: int) -> int:
    queue = LocalTaskQueue(db)
    registry = load_registry(DEFAULT_REGISTRY)
    backend = OllamaBackend(ollama_url, model, timeout=timeout)
    root = Path(workspace)
    root.mkdir(parents=True, exist_ok=True)
    status_path = root / studio / "WORKFORCE_STATUS.json"
    specialist_ids = enqueue_specialist_tasks(queue, registry, studio)
    worker_name = f"jarvis-{studio}-specialists"
    for task_id in specialist_ids:
        task = next(t for t in queue.list_tasks() if t["id"] == task_id)
        agent_id = task["payload"]["agent_id"]
        if not run_monitored_task(queue, task_id, agent_id, backend, worker_name, root, status_path):
            raise RuntimeError(f"No specialist task was available for {agent_id}")
        finished = next(t for t in queue.list_tasks() if t["id"] == task_id)
        if finished["status"] != "completed":
            raise RuntimeError(f"Specialist {agent_id} did not complete: {finished.get('error')}")
        write_activity_snapshot(queue, status_path)
    lead_task = enqueue_lead_synthesis(queue, registry, studio, root)
    lead_record = next(t for t in queue.list_tasks() if t["id"] == lead_task)
    lead_id = lead_record["payload"]["agent_id"]
    write_activity_snapshot(queue, status_path, lead_id)
    if not process_one(queue, backend, f"jarvis-{studio}-lead", workspace=root, timeout=timeout):
        raise RuntimeError("Studio lead task was not available")
    result = next(t for t in queue.list_tasks() if t["id"] == lead_task)
    if result["status"] != "completed":
        raise RuntimeError(f"Studio lead did not complete: {result.get('error')}")
    write_activity_snapshot(queue, status_path)
    print(f"Activated 4 specialists and studio lead for {studio}; all 5 tasks completed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    return run_studio(args.studio, args.db, args.workspace,
                      args.ollama_url, args.model, args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
