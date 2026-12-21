#!/usr/bin/env python3
"""Run one independent lead-to-lead peer review per studio after round one."""
from __future__ import annotations

import argparse
import os
import subprocess
import threading
from pathlib import Path

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.agent_workforce import (
    DEFAULT_REGISTRY, enqueue_peer_reviews, load_registry, write_activity_snapshot,
)
from orchestration.local_queue import LocalTaskQueue
from orchestration.workspace_safety import read_workspace_text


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


def run_reviews(db: str, workspace: str, ollama_url: str, model: str, timeout: int) -> int:
    queue = LocalTaskQueue(db)
    registry = load_registry(DEFAULT_REGISTRY)
    backend = OllamaBackend(ollama_url, model, timeout=timeout)
    root = Path(workspace).resolve()
    task_ids = enqueue_peer_reviews(queue, registry, root)
    status_path = root / "workforce" / "PEER_REVIEW_ACTIVITY.json"
    for task_id in task_ids:
        task = next(t for t in queue.list_tasks() if t["id"] == task_id)
        agent_id = task["payload"]["agent_id"]
        if not run_monitored_task(queue, task_id, agent_id, backend,
                                  f"jarvis-peer-{agent_id}", root, status_path):
            raise RuntimeError(f"No peer review task available for {agent_id}")
        result = next(t for t in queue.list_tasks() if t["id"] == task_id)
        if result["status"] != "completed":
            raise RuntimeError(f"Peer review by {agent_id} failed: {result.get('error')}")
        write_activity_snapshot(queue, status_path, workspace_root=root)
    for index, reviewer_studio in enumerate(("direction", "engineering", "worldbuilding", "art", "gameplay", "ai", "audio", "economy", "qa", "performance")):
        target_studio = ("direction", "engineering", "worldbuilding", "art", "gameplay", "ai", "audio", "economy", "qa", "performance")[(index + 1) % 10]
        review_text = read_workspace_text(
            root, f"{target_studio}/PEER_REVIEW.md", max_chars=10_000, max_bytes=40_000
        )
        if review_text is None or "REVIEW STATUS: COMPLETED" not in review_text:
            raise RuntimeError(f"Peer review for {target_studio} is missing its completion marker")
    print(f"Completed {len(task_ids)} independent lead-to-lead peer reviews.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    return run_reviews(args.db, args.workspace, args.ollama_url, args.model, args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
