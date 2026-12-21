#!/usr/bin/env python3
"""Run four studio specialists followed by their lead using the free local model."""
from __future__ import annotations

import argparse
import os
import subprocess
import threading
from pathlib import Path

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.agent_workforce import (
    DEFAULT_REGISTRY, enqueue_lead_synthesis, enqueue_specialist_tasks,
    load_registry, write_activity_snapshot,
)
from orchestration.local_queue import LocalTaskQueue


def publish_activity(status_path: Path, agent_id: str, state: str) -> None:
    if os.environ.get("JARVIS_PUBLISH_WORKFORCE_STATUS") != "1":
        return
    try:
        subprocess.run(["git", "add", str(status_path)], check=True)
        changed = subprocess.run(["git", "diff", "--cached", "--quiet"], check=False)
        if changed.returncode == 1:
            subprocess.run(["git", "commit", "-m",
                            f"Jarvis activity: {agent_id} is {state}"], check=True)
            subprocess.run(["git", "push", "origin",
                            "HEAD:" + os.environ["GITHUB_REF_NAME"]], check=True)
        elif changed.returncode != 0:
            raise RuntimeError("Could not inspect staged workforce activity")
    except (OSError, subprocess.CalledProcessError, KeyError) as exc:
        print(f"WARNING: could not publish live workforce activity: {exc}")


def run_monitored_task(queue, task_id: str, agent_id: str, backend, worker: str,
                       workspace: Path, status_path: Path) -> bool:
    stop = threading.Event()
    last_state = "queued"

    def monitor() -> None:
        nonlocal last_state
        while not stop.wait(2):
            record = next((item for item in queue.list_tasks() if item["id"] == task_id), None)
            if record and record["status"] != last_state:
                last_state = record["status"]
                active = agent_id if last_state == "leased" else None
                write_activity_snapshot(queue, status_path, active, workspace_root=workspace)
                publish_activity(status_path, agent_id, last_state)

    write_activity_snapshot(queue, status_path, workspace_root=workspace)
    watcher = threading.Thread(target=monitor, daemon=True)
    watcher.start()
    try:
        return process_one(queue, backend, worker, workspace=workspace, lease_seconds=1200)
    finally:
        stop.set()
        watcher.join(timeout=3)
        record = next((item for item in queue.list_tasks() if item["id"] == task_id), None)
        state = record["status"] if record else "unknown"
        write_activity_snapshot(queue, status_path, workspace_root=workspace)
        publish_activity(status_path, agent_id, state)


def run_studio(studio: str, db: str, workspace: str, ollama_url: str,
               model: str, timeout: int) -> int:
    queue = LocalTaskQueue(db)
    registry = load_registry(DEFAULT_REGISTRY)
    backend = OllamaBackend(ollama_url, model, timeout=timeout)
    root = Path(workspace).resolve()
    root.mkdir(parents=True, exist_ok=True)
    status_path = root / studio / "WORKFORCE_STATUS.json"
    specialist_ids = enqueue_specialist_tasks(queue, registry, studio, root)
    worker_name = f"jarvis-{studio}-specialists"
    for task_id in specialist_ids:
        task = next(t for t in queue.list_tasks() if t["id"] == task_id)
        agent_id = task["payload"]["agent_id"]
        if not run_monitored_task(queue, task_id, agent_id, backend, worker_name, root, status_path):
            raise RuntimeError(f"No specialist task was available for {agent_id}")
        finished = next(t for t in queue.list_tasks() if t["id"] == task_id)
        if finished["status"] != "completed":
            raise RuntimeError(f"Specialist {agent_id} did not complete: {finished.get('error')}")
        write_activity_snapshot(queue, status_path, workspace_root=root)
    lead_task = enqueue_lead_synthesis(queue, registry, studio, root)
    lead_record = next(t for t in queue.list_tasks() if t["id"] == lead_task)
    lead_id = lead_record["payload"]["agent_id"]
    if not run_monitored_task(queue, lead_task, lead_id, backend,
                              f"jarvis-{studio}-lead", root, status_path):
        raise RuntimeError("Studio lead task was not available")
    result = next(t for t in queue.list_tasks() if t["id"] == lead_task)
    if result["status"] != "completed":
        raise RuntimeError(f"Studio lead did not complete: {result.get('error')}")
    write_activity_snapshot(queue, status_path, workspace_root=root)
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
