#!/usr/bin/env python3
"""Seed and inspect the ten independent Jarvis game-contender teams.

This schedules ten durable studio work packets. It does not start ten processes
or claim that the 500 registered identities are active agents.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .local_queue import LocalTaskQueue, QueueError
except ImportError:
    from local_queue import LocalTaskQueue, QueueError

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "agents" / "registry" / "agents.json"
DEFAULT_DB = ROOT / "orchestration" / "local_tasks.sqlite3"

STUDIO_PROMPTS = {
    "direction": "Interpret epic as a bold, original overall experience. Define a strong player fantasy and a complete, achievable core loop.",
    "engineering": "Interpret epic through interacting game systems and emergent outcomes. Invent a complete game whose systems create surprising player stories.",
    "worldbuilding": "Interpret epic through discovery, place, mystery, and environmental storytelling. Make exploration itself the central pleasure.",
    "art": "Interpret epic through a distinctive visual identity, readable composition, expressive motion, and visual storytelling. The game must still have a playable loop.",
    "gameplay": "Interpret epic through expressive controls, mastery, movement, and satisfying decisions. Make the first minute immediately understandable.",
    "ai": "Interpret epic as a living world with believable non-player characters, routines, relationships, and systemic reactions. Keep the prototype technically small.",
    "audio": "Interpret epic through atmosphere, rhythm, spatial sound, and audio-led feedback. Represent audio ideas in a runnable prototype using browser-native sound where practical.",
    "economy": "Interpret epic through a changing civilization, building, trade, resource choices, and visible consequences. Avoid grind-only loops.",
    "qa": "Interpret epic through player freedom, resilience, accessibility, and systemic experimentation. Make a complete game that welcomes multiple approaches.",
    "performance": "Interpret epic as a technically ambitious but efficient experience. Demonstrate a measurable visual or simulation effect with graceful fallbacks.",
}

MODEL_REQUIRED_FILES = [
    "CONCEPT.md",
    "DESIGN.md",
    "index.html",
    "src/main.js",
    "src/style.css",
    "README.md",
    "TEST_PLAN.md",
]
HONEST_RECORD_FILES = ["PLAYTEST_REPORT.md", "PEER_REVIEW.md", "REVISION_LOG.md"]
REQUIRED_FILES = MODEL_REQUIRED_FILES + HONEST_RECORD_FILES

COMMON_RULES = [
    "Invent an independent game. Do not assume a shared genre or copy another team's concept.",
    "Make a small complete browser-playable prototype, not a static mockup or feature wishlist.",
    "Use only free browser-native technologies and text/vector/CSS assets; no paid assets, APIs, libraries, or services.",
    "Keep content age-appropriate and non-graphic; do not include weapons, self-harm, drugs, gambling, sexual content, or real-world harmful instructions.",
    "Create complete source files with readable controls, a start state, a repeatable core loop, and a restart/continue state.",
    "Do not claim that code was executed, built, simulated, benchmarked, or playtested. Report these as not yet run.",
    "Keep the prototype small enough to review. Explain how to run it with a local static file server or browser.",
]

def load_registry(path: str | Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    try:
        registry = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read agent registry: {exc}") from exc
    studios = registry.get("studios")
    agents = registry.get("agents")
    if not isinstance(studios, list) or len(studios) != 10:
        raise ValueError("Registry must contain exactly ten studios")
    if not isinstance(agents, list) or len(agents) != 500:
        raise ValueError("Registry must contain exactly 500 registered identities")
    ids = [agent.get("id") for agent in agents]
    if len(set(ids)) != 500:
        raise ValueError("Agent IDs must be unique")
    for agent in agents:
        if agent.get("status") != "registered" or agent.get("execution_state") != "not_started":
            raise ValueError("Registry contains an identity with an unexpected execution state")
    return registry


def seed_competition(
    queue: LocalTaskQueue, registry_path: str | Path = DEFAULT_REGISTRY,
    selected_studio: str | None = None,
    repair_feedback: str = "",
) -> list[dict[str, str]]:
    registry = load_registry(registry_path)
    available = {studio["id"] for studio in registry["studios"]}
    if selected_studio is not None and selected_studio not in available:
        raise ValueError("Unknown studio: " + selected_studio)
    scheduled: list[dict[str, str]] = []
    for studio in registry["studios"]:
        if selected_studio is not None and studio["id"] != selected_studio:
            continue
        studio_id = studio["id"]
        members = [agent for agent in registry["agents"] if agent["studio"] == studio_id]
        if len(members) != 50:
            raise ValueError(f"Studio {studio_id} must have exactly 50 registered identities")
        leads = [agent for agent in members if agent.get("tier") == "lead"]
        if not leads:
            raise ValueError(f"Studio {studio_id} has no registered lead identity")
        lead = leads[0]
        brief = (
            "You are preparing the independent first-round contender for the studio "
            + studio_id + ".\n\n"
            + STUDIO_PROMPTS[studio_id] + "\n\n"
            + "Competition brief: each studio independently interprets "
            + '"the most epic game of all time". Do not coordinate or converge with other studios.\n\n'
            + "Generate exactly these seven model files: " + ", ".join(MODEL_REQUIRED_FILES) + ".\n"
            + "The worker writes files under game/contenders/" + studio_id + "/, so paths in the JSON package must be relative to that folder. "
            + "Make each design document concise. Build a complete, small browser game in index.html, src/main.js, and src/style.css; keep the code compact and playable. "
            + "README.md must contain local run instructions. TEST_PLAN.md must list repeatable checks but must not claim they were run. "
            + "The worker will add three clearly labeled honest pending records for playtesting, peer review, and revision history. Do not invent evidence.\n\n"
            + "Rules:\n- " + "\n- ".join(COMMON_RULES)
        )
        payload = {
            "phase": "independent_first_round",
            "repair_feedback": repair_feedback[:12000],
            "team_id": studio_id,
            "studio": studio_id,
            "studio_focus": studio.get("focus", ""),
            "assigned_lead_identity": lead["id"],
            "registered_team_size": len(members),
            "registered_team_identity_ids": [agent["id"] for agent in members],
            "studio_interpretation_prompt": STUDIO_PROMPTS[studio_id],
            "brief": brief,
            "required_deliverables": MODEL_REQUIRED_FILES,
            "honest_records_added_by_worker": HONEST_RECORD_FILES,
            "rules": COMMON_RULES,
            "execution_note": (
                "This is one queued studio task. The 50 identities are registered role definitions, "
                "not 50 running processes. Do not claim individual agents executed."
            ),
        }
        task_id = queue.enqueue(
            title=f"Independent contender: {studio_id}",
            payload=payload,
            dedupe_key=f"game-jam:round-1:{studio_id}",
        )
        scheduled.append({"studio": studio_id, "task_id": task_id, "lead": lead["id"]})
    return scheduled


def summarize(queue: LocalTaskQueue) -> dict[str, Any]:
    tasks = queue.list_tasks()
    by_status = Counter(task["status"] for task in tasks)
    by_studio: dict[str, str] = {}
    for task in tasks:
        studio = task.get("payload", {}).get("team_id")
        if studio:
            by_studio[studio] = task["status"]
    return {
        "total_tasks": len(tasks),
        "by_status": dict(sorted(by_status.items())),
        "game_jam_studios": dict(sorted(by_studio.items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite queue database path")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="agent registry JSON")
    commands = parser.add_subparsers(dest="command", required=True)
    seed = commands.add_parser("seed", help="idempotently enqueue ten independent studio contenders")
    seed.add_argument("--studio", choices=sorted(STUDIO_PROMPTS), help="seed only one studio (for isolated parallel runners)")
    seed.add_argument("--repair-feedback", default="", help="diagnostics from the previous failed attempt")
    commands.add_parser("status", help="show queue and contender task status")
    args = parser.parse_args(argv)
    try:
        queue = LocalTaskQueue(args.db)
        if args.command == "seed":
            scheduled = seed_competition(queue, args.registry, args.studio, args.repair_feedback)
            print(json.dumps({
                "scheduled_studio_tasks": len(scheduled),
                "selected_studio": args.studio or "all",
                "tasks": scheduled,
                "execution_note": "Queued work only; no AI agents or game builds were started.",
            }, indent=2))
        else:
            print(json.dumps(summarize(queue), indent=2))
    except (QueueError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
