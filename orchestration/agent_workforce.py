#!/usr/bin/env python3
"""Plan and report real, bounded specialist work for Jarvis studio teams.

Five identities per studio cycle are activated: one lead and four specialists.
Each specialist gets an independent queued task and writes a separate artifact.
The lead task is enqueued only after all four specialist artifacts exist. This is
a small, auditable workforce, not 500 simultaneous model instances.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .local_queue import LocalTaskQueue
except ImportError:
    from local_queue import LocalTaskQueue

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "agents" / "registry" / "agents.json"
STUDIOS = ("direction", "engineering", "worldbuilding", "art", "gameplay",
           "ai", "audio", "economy", "qa", "performance")
SPECIALIST_COUNT = 4
MAX_EVIDENCE_CHARS = 6000

MAX_EVIDENCE_BYTES = 12_000


def _read_evidence_file(root: str | Path, relative: str, max_chars: int) -> str | None:
    """Read bounded contender evidence without following workspace symlinks."""
    workspace_root = Path(root).resolve()
    path = Path(relative)
    if path.is_absolute() or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError("Unsafe contender evidence path: " + relative[:120])
    candidate = workspace_root / path
    current = workspace_root
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Refusing symbolic-link contender evidence: " + relative[:120])
    if not candidate.is_file():
        return None
    resolved = candidate.resolve()
    if workspace_root not in resolved.parents:
        raise ValueError("Contender evidence escaped its workspace: " + relative[:120])
    try:
        with candidate.open("rb") as source:
            raw = source.read(MAX_EVIDENCE_BYTES + 1)
    except OSError as exc:
        raise ValueError("Cannot read contender evidence: " + relative[:120]) from exc
    if len(raw) > MAX_EVIDENCE_BYTES:
        raise ValueError("Contender evidence exceeds 12 KB: " + relative[:120])
    try:
        return raw.decode("utf-8")[:max_chars]
    except UnicodeDecodeError as exc:
        raise ValueError("Contender evidence is not valid UTF-8: " + relative[:120]) from exc


def load_registry(path: str | Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    agents = data.get("agents")
    if not isinstance(agents, list) or len(agents) != 500:
        raise ValueError("Expected 500 registered specialist identities")
    return data


def studio_roster(registry: dict[str, Any], studio: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if studio not in STUDIOS:
        raise ValueError("Unknown studio: " + studio)
    members = [a for a in registry["agents"] if a.get("studio") == studio]
    leads = [a for a in members if a.get("tier") == "lead"]
    specialists = [a for a in members if a.get("tier") != "lead"]
    if len(members) != 50 or not leads or len(specialists) < SPECIALIST_COUNT:
        raise ValueError("Studio must have 50 registered identities, a lead, and four specialists")
    return leads[0], specialists[:SPECIALIST_COUNT]


def enqueue_specialist_tasks(queue: LocalTaskQueue, registry: dict[str, Any],
                             studio: str, workspace: str | Path = "game/contenders") -> list[str]:
    lead, specialists = studio_roster(registry, studio)
    root = Path(workspace).resolve()
    source_context = []
    for relative in ("CONCEPT.md", "DESIGN.md", "README.md", "TEST_PLAN.md"):
        content = _read_evidence_file(root, f"{studio}/{relative}", 2500)
        if content is not None:
            source_context.append(f"--- {relative} ---\n{content}")
    if not source_context:
        raise ValueError(f"Cannot activate specialists for {studio}: no contender source files found")
    task_ids = []
    for index, agent in enumerate(specialists, start=1):
        role = str(agent.get("specialization", "specialist"))
        artifact = f"collaboration/{agent['id']}.md"
        brief = (
            f"You are {agent['id']}, a {role} specialist in the {studio} studio. "
            "Independently inspect the studio's game concept and design files. "
            "Produce one concise, concrete contribution: identify design implications, "
            "specific improvements, risks, and acceptance checks from your specialty. "
            "Do not rewrite the whole game, do not invent test results, and do not claim "
            "to have executed code. Use the existing contender files as context where "
            "they are included in the task. Save your complete contribution only at "
            f"{artifact}. Include your identity, specialty, recommendations, risks, "
            "and measurable acceptance checks.\n\nCONTENDER SOURCE EVIDENCE:\n"
            + "\n\n".join(source_context)
        )
        payload = {
            "team_id": studio,
            "workforce_phase": "specialist_contribution",
            "agent_id": agent["id"],
            "agent_role": role,
            "assigned_lead_identity": lead["id"],
            "required_deliverables": [artifact],
            "brief": brief,
            "execution_note": "One specialist identity is assigned to one independent model task.",
        }
        task_ids.append(queue.enqueue(
            f"{studio} specialist contribution: {agent['id']} ({role})",
            payload, dedupe_key=f"jarvis:team:{studio}:specialist:{agent['id']}",
        ))
    return task_ids


def enqueue_lead_synthesis(queue: LocalTaskQueue, registry: dict[str, Any],
                           studio: str, workspace: str | Path) -> str:
    lead, specialists = studio_roster(registry, studio)
    root = Path(workspace).resolve()
    contributions = []
    for agent in specialists:
        relative = f"{studio}/collaboration/{agent['id']}.md"
        content = _read_evidence_file(root, relative, MAX_EVIDENCE_CHARS)
        if content is None:
            raise ValueError(f"Cannot activate studio lead: missing specialist contribution {agent['id']}")
        contributions.append(f"--- {agent['id']} ({agent.get('specialization', 'specialist')}) ---\n{content}")
    brief = (
        f"You are studio lead {lead['id']} for {studio}. Read the four specialist "
        "contributions below and produce a coordinated decision. Resolve conflicts, "
        "identify the strongest recommendations, assign follow-up priorities, and "
        "state which suggestions are accepted, deferred, or rejected with reasons. "
        "Do not claim changes were implemented or tested. Save the complete decision "
        "at TEAM_DECISION.md.\n\nSPECIALIST CONTRIBUTIONS:\n"
        + "\n\n".join(contributions)
    )
    return queue.enqueue(
        f"{studio} studio lead synthesis: {lead['id']}",
        {"team_id": studio, "workforce_phase": "lead_synthesis",
         "agent_id": lead["id"], "agent_role": "studio lead",
         "required_deliverables": ["TEAM_DECISION.md"], "brief": brief},
        dedupe_key=f"jarvis:team:{studio}:lead-synthesis",
    )


def enqueue_peer_reviews(queue: LocalTaskQueue, registry: dict[str, Any],
                         workspace: str | Path) -> list[str]:
    """Create a ring of independent reviews: each studio lead reviews the next studio."""
    root = Path(workspace)
    ids = []
    for index, reviewer_studio in enumerate(STUDIOS):
        target_studio = STUDIOS[(index + 1) % len(STUDIOS)]
        reviewer, _ = studio_roster(registry, reviewer_studio)
        evidence = []
        for relative in ("CONCEPT.md", "DESIGN.md", "README.md", "TEST_PLAN.md"):
            content = _read_evidence_file(root, f"{target_studio}/{relative}", 2500)
            if content is not None:
                evidence.append(f"--- {relative} ---\n{content}")
        if not evidence:
            raise ValueError(f"Cannot review {target_studio}: no contender evidence found")
        brief = (
            f"You are {reviewer['id']}, lead of the independent {reviewer_studio} studio. "
            f"Review the {target_studio} contender using only the evidence below. "
            "Write a fair, specific peer review: strengths, unclear claims, design risks, "
            "accessibility and usability concerns, and three actionable improvements. "
            "Separate evidence from opinion. Do not claim you ran or played the game. "
            "Save the review at PEER_REVIEW.md in the target contender's folder. "
            "The first line must be exactly: REVIEW STATUS: COMPLETED. "
            "Identify both reviewer and target studio.\n\n"
            + "\n\n".join(evidence)
        )
        ids.append(queue.enqueue(
            f"Independent peer review: {reviewer_studio} reviews {target_studio}",
            {"team_id": target_studio, "workforce_phase": "peer_review",
             "agent_id": reviewer["id"], "agent_role": "independent peer reviewer",
             "reviewer_studio": reviewer_studio, "target_studio": target_studio,
             "required_deliverables": ["PEER_REVIEW.md"], "brief": brief},
            dedupe_key=f"jarvis:peer-review:{reviewer_studio}:{target_studio}",
        ))
    return ids


def activity_snapshot(queue: LocalTaskQueue) -> dict[str, Any]:
    tasks = queue.list_tasks()
    counts = Counter(task["status"] for task in tasks)
    agents = []
    for task in tasks:
        payload = task.get("payload", {})
        agent_id = payload.get("agent_id")
        if not agent_id:
            continue
        status = task["status"]
        agents.append({
            "agent_id": agent_id,
            "studio": payload.get("team_id"),
            "reviewing_studio": payload.get("reviewer_studio"),
            "target_studio": payload.get("target_studio"),
            "role": payload.get("agent_role", "specialist"),
            "phase": payload.get("workforce_phase", "unknown"),
            "state": {"queued": "waiting", "leased": "working",
                      "completed": "finished", "failed": "needs_attention"}.get(status, status),
            "attempts": task.get("attempts", 0),
            "task_id": task["id"],
        })
    return {
        "task_counts": dict(sorted(counts.items())),
        "agents": agents,
        "active_count": sum(a["state"] == "working" for a in agents),
        "waiting_count": sum(a["state"] == "waiting" for a in agents),
        "finished_count": sum(a["state"] == "finished" for a in agents),
        "needs_attention_count": sum(a["state"] == "needs_attention" for a in agents),
    }


def write_activity_snapshot(queue: LocalTaskQueue, path: str | Path,
                            active_agent: str | None = None) -> dict[str, Any]:
    snapshot = activity_snapshot(queue)
    snapshot["currently_processing_agent"] = active_agent
    snapshot["updated_at_utc"] = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc).isoformat()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return snapshot
