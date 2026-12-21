#!/usr/bin/env python3
"""Validate Jarvis orchestration infrastructure without starting game-generation work."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_FILES = (
    "orchestration/local_queue.py",
    "orchestration/ai_worker.py",
    "orchestration/agent_workforce.py",
    "orchestration/swarm_coordinator.py",
    "orchestration/config.json",
    "agents/registry/agents.json",
    "scripts/live_status.py",
    "scripts/validate_jarvis.py",
)


def validate() -> list[str]:
    problems = [f"Missing core file: {path}" for path in CORE_FILES if not (ROOT / path).is_file()]
    if problems:
        return problems

    try:
        registry = json.loads((ROOT / "agents/registry/agents.json").read_text(encoding="utf-8"))
        config = json.loads((ROOT / "orchestration/config.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Could not read Jarvis configuration: {exc}"]

    agents = registry.get("agents")
    studios = registry.get("studios")
    if not isinstance(agents, list) or len(agents) != 500:
        problems.append("Agent registry must contain exactly 500 role definitions.")
        agents = []
    if not isinstance(studios, list) or len(studios) != 10:
        problems.append("Agent registry must contain exactly 10 studios.")
        studios = []

    ids = [agent.get("id") for agent in agents if isinstance(agent, dict)]
    if len(ids) != len(agents) or len(set(ids)) != len(ids):
        problems.append("Every registered role must have a unique ID.")
    counts = Counter(agent.get("studio") for agent in agents if isinstance(agent, dict))
    if len(counts) != 10 or any(count != 50 for count in counts.values()):
        problems.append("Each of the 10 studios must contain exactly 50 registered role definitions.")
    for agent in agents:
        if not isinstance(agent, dict):
            problems.append("Registry contains a malformed role entry.")
            break
        if agent.get("status") != "registered" or agent.get("execution_state") != "not_started":
            problems.append("Registry role states must not falsely imply that definitions are active agents.")
            break

    pool = config.get("worker_pool", {})
    minimum = pool.get("minimum")
    maximum = pool.get("maximum")
    initial = pool.get("initial_concurrency")
    if not all(isinstance(value, int) for value in (minimum, maximum, initial)):
        problems.append("Worker-pool concurrency limits must be integers.")
    elif not (1 <= minimum <= initial <= maximum):
        problems.append("Worker-pool limits must satisfy 1 <= minimum <= initial <= maximum.")
    if "approval_required_for" not in config or not config["approval_required_for"]:
        problems.append("Explicit approval gates must be configured.")

    return problems


def main() -> int:
    problems = validate()
    if problems:
        for problem in problems:
            print("FAIL: " + problem)
        return 1
    print("PASS: Jarvis core files, registry invariants, worker limits, and approval gates are valid.")
    print("NOTE: This is structural validation, not proof of live cloud operation or MCP connectivity.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
