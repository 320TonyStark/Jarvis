#!/usr/bin/env python3
"""Apply peer-review feedback to all ten contenders and re-run their checks.

Each studio receives up to three bounded revision attempts. A revision is only
accepted after the required package, JavaScript syntax, and Chromium smoke
checks pass. Peer-review text is preserved as source evidence.
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Any

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.local_queue import LocalTaskQueue
from orchestration.workspace_safety import read_workspace_text, write_workspace_text
from scripts.browser_smoke_test import run_browser_check
from scripts.gameplay_simulation import run_simulation
from scripts.validate_contender import validate_contender

STUDIOS = (
    "direction", "engineering", "worldbuilding", "art", "gameplay",
    "ai", "audio", "economy", "qa", "performance",
)
REVISION_FILES = (
    "CONCEPT.md", "DESIGN.md", "index.html", "src/main.js",
    "src/style.css", "README.md", "TEST_PLAN.md", "REVISION_LOG.md",
)


def read_evidence(folder: Path) -> str:
    root = folder.parent.resolve()
    chunks = []
    peer_review = None
    for relative in (
        "CONCEPT.md", "DESIGN.md", "README.md", "TEST_PLAN.md",
        "TEAM_DECISION.md", "PEER_REVIEW.md", "REVISION_LOG.md",
    ):
        content = read_workspace_text(
            root, f"{folder.name}/{relative}", max_chars=9000, max_bytes=40_000
        )
        if relative == "PEER_REVIEW.md":
            peer_review = content
        if content is not None:
            chunks.append(f"--- {relative} ---\n{content}")
    if peer_review is None:
        raise ValueError(f"Missing peer review for {folder.name}")
    if "REVIEW STATUS: COMPLETED" not in peer_review:
        raise ValueError(f"Peer review is not marked complete for {folder.name}")
    return "\n\n".join(chunks)


def build_revision_payload(studio: str, folder: Path, attempt: int,
                           feedback: str = "") -> dict[str, Any]:
    evidence = read_evidence(folder)
    brief = (
        f"Revise the {studio} studio contender using its actual team decision and "
        "independent peer review. This is a code-changing revision task, not a new game "
        "proposal. Preserve the contender's distinctive concept and all working features. "
        "Prioritize concrete, actionable peer-review findings and accepted team decisions. "
        "Resolve or explicitly document rejected/deferred suggestions. Improve the playable "
        "browser prototype, usability, clarity, and correctness where the evidence supports it. "
        "Do not invent tests, screenshots, benchmarks, human playtests, or performance results. "
        "Return complete updated contents for every required path, including an honest "
        "REVISION_LOG.md that lists each review finding, action taken, and any deferred item. "
        "Do not modify PEER_REVIEW.md or TEAM_DECISION.md.\n\n"
        "REQUIRED PATHS (each exactly once): " + ", ".join(REVISION_FILES) +
        "\n\nSOURCE EVIDENCE:\n" + evidence
    )
    return {
        "team_id": studio,
        "phase": "evidence_based_revision",
        "revision_attempt": attempt,
        "repair_feedback": feedback[:10000],
        "required_deliverables": list(REVISION_FILES),
        "brief": brief,
    }


def run_revision_round(db: str, workspace: str, ollama_url: str,
                       model: str, timeout: int, max_attempts: int = 3) -> int:
    root = Path(workspace)
    queue = LocalTaskQueue(db)
    backend = OllamaBackend(ollama_url, model, timeout=timeout)
    failures = []
    for studio in STUDIOS:
        folder = root / studio
        feedback = ""
        accepted = False
        for attempt in range(1, max_attempts + 1):
            task_id = queue.enqueue(
                f"Evidence-based revision: {studio}, attempt {attempt}",
                build_revision_payload(studio, folder, attempt, feedback),
                dedupe_key=f"jarvis:revision:{studio}:attempt:{attempt}",
            )
            # The worker can requeue one transient/model-format failure itself.
            for _ in range(2):
                task = next(t for t in queue.list_tasks() if t["id"] == task_id)
                if task["status"] != "queued":
                    break
                process_one(queue, backend, f"jarvis-revision-{studio}",
                            workspace=root, lease_seconds=1200)
            task = next(t for t in queue.list_tasks() if t["id"] == task_id)
            if task["status"] != "completed":
                feedback = "Worker did not complete the revision task: " + str(task.get("error", "unknown error"))
                continue
            try:
                validate_contender(studio, root)
                syntax = subprocess.run(
                    ["node", "--check", str(folder / "src" / "main.js")],
                    capture_output=True, text=True, timeout=30, check=False,
                )
                if syntax.returncode:
                    raise RuntimeError("JavaScript syntax check failed: " + syntax.stderr[:1500])
                passed, report = run_browser_check(
                    studio, root, "artifacts/browser-playtests/revision-round"
                )
                write_workspace_text(root, f"{studio}/PLAYTEST_REPORT.md", report)
                if not passed:
                    raise RuntimeError("Chromium smoke test failed; see PLAYTEST_REPORT.md")
                simulation_passed, simulation_report = run_simulation(
                    studio, root, "artifacts/gameplay-simulations", duration_seconds=8
                )
                write_workspace_text(root, f"{studio}/SIMULATION_REPORT.md", simulation_report)
                if not simulation_passed:
                    raise RuntimeError("Automated gameplay input simulation failed; see SIMULATION_REPORT.md")
                accepted = True
                print(f"PASS: {studio} revision {attempt} passed package, syntax, and Chromium smoke checks.")
                break
            except Exception as exc:
                feedback = f"Revision attempt {attempt} failed external verification: {type(exc).__name__}: {str(exc)[:3000]}"
                print(feedback)
        if not accepted:
            failures.append(studio)
    close = getattr(backend, "close", None)
    if close:
        close()
    if failures:
        raise RuntimeError("Revision round needs attention for: " + ", ".join(failures))
    print("All ten revised contenders passed the checks that actually ran.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--max-attempts", type=int, default=3)
    args = parser.parse_args()
    return run_revision_round(args.db, args.workspace, args.ollama_url,
                              args.model, args.timeout, args.max_attempts)


if __name__ == "__main__":
    raise SystemExit(main())
