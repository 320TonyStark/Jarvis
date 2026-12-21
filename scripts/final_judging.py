#!/usr/bin/env python3
"""Create an evidence-labelled, provisional AI scorecard for each revised contender."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from orchestration.ai_worker import OllamaBackend, process_one
from orchestration.local_queue import LocalTaskQueue
from orchestration.workspace_safety import read_workspace_text, write_workspace_text

STUDIOS = (
    "direction", "engineering", "worldbuilding", "art", "gameplay",
    "ai", "audio", "economy", "qa", "performance",
)
WEIGHTS = {
    "originality_identity": 15,
    "fun_engagement": 20,
    "depth_agency": 10,
    "world_level_design": 10,
    "art_presentation": 10,
    "accessibility_usability": 10,
    "stability_correctness": 10,
    "performance_scalability": 10,
    "replayability": 5,
}
EVIDENCE = {"verified", "observed", "design-only", "unknown"}


def calculate_weighted_total(scores: dict[str, dict[str, Any]]) -> float:
    if set(scores) != set(WEIGHTS):
        raise ValueError("Scorecard must contain every rubric category exactly once")
    total = 0.0
    for category, weight in WEIGHTS.items():
        score = scores[category].get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 10:
            raise ValueError(f"Invalid 0–10 score for {category}")
        total += float(score) * weight
    return round(total / 10.0, 2)


def validate_scorecard(raw: str, studio: str, evidence_text: str) -> dict[str, Any]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("AI score file is not valid JSON") from exc
    if not isinstance(value, dict) or value.get("studio") != studio:
        raise ValueError("AI score file has the wrong studio identifier")
    scores = value.get("scores")
    if not isinstance(scores, dict) or set(scores) != set(WEIGHTS):
        raise ValueError("AI score file does not contain the exact rubric categories")
    normalized = {}
    has_automated_pass = (
        "Result:** PASS" in evidence_text
        and "Result:** PASS" in evidence_text[evidence_text.find("SIMULATION"):] 
        if "SIMULATION" in evidence_text else False
    )
    for category, weight in WEIGHTS.items():
        item = scores[category]
        if not isinstance(item, dict):
            raise ValueError(f"Invalid score entry: {category}")
        score = item.get("score")
        label = str(item.get("evidence", "unknown")).strip().lower()
        justification = item.get("justification")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 10:
            raise ValueError(f"Invalid 0–10 score for {category}")
        if label not in EVIDENCE:
            raise ValueError(f"Invalid evidence label for {category}")
        if not isinstance(justification, str) or not 12 <= len(justification.strip()) <= 1200:
            raise ValueError(f"Missing evidence-based justification for {category}")
        # The repository currently has no human playtest or target-hardware benchmark.
        if category == "performance_scalability":
            label = "unknown"
        elif category != "stability_correctness" and label in {"verified", "observed"}:
            label = "design-only"
        elif category == "stability_correctness" and label in {"verified", "observed"} and not has_automated_pass:
            label = "unknown"
        normalized[category] = {
            "score": round(float(score), 2),
            "evidence": label,
            "justification": justification.strip(),
            "weight": weight,
        }
    return {
        "studio": studio,
        "scores": normalized,
        "weighted_total": calculate_weighted_total(normalized),
        "strengths": _short_list(value.get("strengths")),
        "risks": _short_list(value.get("risks")),
        "recommendation": str(value.get("recommendation", "No recommendation supplied"))[:1600],
    }


def _short_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip()[:500] for item in value[:6] if str(item).strip()]


def read_judging_evidence(folder: Path) -> str:
    root = folder.parent.resolve()
    chunks = []
    for relative, limit in (
        ("CONCEPT.md", 5000), ("DESIGN.md", 7000), ("README.md", 3000),
        ("TEST_PLAN.md", 3000), ("TEAM_DECISION.md", 5000),
        ("PEER_REVIEW.md", 5000), ("REVISION_LOG.md", 4000),
        ("PLAYTEST_REPORT.md", 3500), ("SIMULATION_REPORT.md", 3500),
        ("index.html", 3000), ("src/main.js", 9000), ("src/style.css", 4000),
    ):
        content = read_workspace_text(
            root, f"{folder.name}/{relative}", max_chars=limit, max_bytes=12_000
        )
        if content is not None:
            chunks.append(f"--- {relative} ---\n{content}")
    return "\n\n".join(chunks)


def build_judge_payload(studio: str, folder: Path, attempt: int,
                        feedback: str = "") -> dict[str, Any]:
    evidence = read_judging_evidence(folder)
    rubric = "\n".join(f"- {key}: {weight}%" for key, weight in WEIGHTS.items())
    brief = (
        f"Evaluate the revised {studio} contender as a careful, skeptical game reviewer. "
        "Use only the supplied evidence. Do not reward promises as implemented features. "
        "Score each category from 0 to 10 and provide a concise, specific justification. "
        "Every category must use one evidence label: verified, observed, design-only, or unknown. "
        "Verified requires a repeatable automated result or artifact; observed requires a human "
        "playtest report. The current workflow has no human playtest and no target-hardware "
        "performance benchmark, so do not label fun, originality, art, replayability, or performance "
        "as verified. Headless timing is diagnostic only. Missing evidence must be unknown, not "
        "an invented high score. Do not assume the game has features absent from its source files.\n\n"
        "Return one JSON object as the complete content of judging/AI_SCORE.json with this exact "
        "shape: {\"studio\":\"studio-id\",\"scores\":{each rubric key:{\"score\":0,\"evidence\":\"unknown\",\"justification\":\"...\"}},"
        "\"strengths\":[...],\"risks\":[...],\"recommendation\":\"...\"}. "
        "Use numeric scores from 0 to 10. Include all nine keys exactly once.\n\n"
        "RUBRIC WEIGHTS:\n" + rubric + "\n\nCONTENDER EVIDENCE:\n" + evidence
    )
    if feedback:
        brief += "\n\nCORRECTION REQUIRED: " + feedback[:3000]
    return {
        "team_id": studio,
        "phase": "provisional_final_judging",
        "judge_role": "skeptical evidence-based game evaluator",
        "judging_attempt": attempt,
        "required_deliverables": ["judging/AI_SCORE.json"],
        "brief": brief,
    }


def render_scorecard(score: dict[str, Any]) -> str:
    lines = [
        f"# Provisional AI Scorecard — {score['studio'].title()}",
        "",
        f"**Weighted score: {score['weighted_total']:.2f}/100**",
        "",
        "| Category | Score | Weight | Evidence | Justification |",
        "|---|---:|---:|---|---|",
    ]
    for category, item in score["scores"].items():
        lines.append(
            f"| {category.replace('_', ' ').title()} | {item['score']:.1f}/10 | "
            f"{item['weight']}% | {item['evidence']} | {item['justification'].replace('|', '/')} |"
        )
    lines += ["", "## Strengths", *[f"- {x}" for x in score["strengths"] or ["Not supplied."]],
              "", "## Risks", *[f"- {x}" for x in score["risks"] or ["Not supplied."]],
              "", "## Recommendation", score["recommendation"], "",
              "**Limit:** This is an AI-assisted, evidence-labelled provisional assessment. It is not a human panel decision, a human playtest, or a target-hardware performance certification.", ""]
    return "\n".join(lines)


def run_final_judging(db: str, workspace: str, ollama_url: str,
                      model: str, timeout: int, max_attempts: int = 2) -> int:
    root = Path(workspace)
    queue = LocalTaskQueue(db)
    backend = OllamaBackend(ollama_url, model, timeout=timeout)
    results = []
    for studio in STUDIOS:
        folder = root / studio
        evidence = read_judging_evidence(folder)
        feedback = ""
        validated = None
        for attempt in range(1, max_attempts + 1):
            task_id = queue.enqueue(
                f"Provisional final judging: {studio}, attempt {attempt}",
                build_judge_payload(studio, folder, attempt, feedback),
                dedupe_key=f"jarvis:final-judging:{studio}:attempt:{attempt}",
            )
            for _ in range(2):
                task = next(t for t in queue.list_tasks() if t["id"] == task_id)
                if task["status"] != "queued":
                    break
                process_one(queue, backend, f"jarvis-judge-{studio}",
                            workspace=root, lease_seconds=1200)
            task = next(t for t in queue.list_tasks() if t["id"] == task_id)
            if task["status"] != "completed":
                feedback = "Judge worker failed: " + str(task.get("error", "unknown error"))
                continue
            path = folder / "judging" / "AI_SCORE.json"
            try:
                raw_scorecard = read_workspace_text(root, f"{studio}/judging/AI_SCORE.json", max_chars=40_000, max_bytes=40_000)
                if raw_scorecard is None:
                    raise ValueError("AI scorecard file is missing")
                validated = validate_scorecard(raw_scorecard, studio, evidence)
                break
            except (OSError, ValueError) as exc:
                feedback = f"Scorecard schema/evidence correction required: {exc}"
        if validated is None:
            raise RuntimeError(f"Could not produce a valid scorecard for {studio}: {feedback}")
        write_workspace_text(root, f"{studio}/FINAL_SCORECARD.md", render_scorecard(validated))
        results.append(validated)
        print(f"Scored {studio}: {validated['weighted_total']:.2f}/100 (provisional AI score)")
    close = getattr(backend, "close", None)
    if close:
        close()
    results.sort(key=lambda item: item["weighted_total"], reverse=True)
    lines = [
        "# Provisional Jarvis Contender Comparison",
        "",
        "This is a transparent AI-assisted comparison, not a final human decision.",
        "Scores are weighted against the shared rubric. Evidence labels limit claims where testing is missing.",
        "",
        "| Rank | Studio | Weighted score |",
        "|---:|---|---:|",
    ]
    for rank, item in enumerate(results, start=1):
        lines.append(f"| {rank} | {item['studio'].title()} | {item['weighted_total']:.2f}/100 |")
    lines += [
        "",
        "## Release blockers still open",
        "- No human playtest evidence has been collected.",
        "- No target-hardware benchmark certifies the 60 FPS requirement.",
        "- Headless browser timing is diagnostic only and is not used as a performance pass.",
        "- A final production game has not been selected, integrated, or release-tested.",
        "",
        "The ranking is a decision aid for the next human review and integration phase, not a claim that Jarvis or the game project is finished.",
        "",
    ]
    write_workspace_text(root, "FINAL_JUDGING_SUMMARY.md", "\n".join(lines))
    print("Provisional comparison written to FINAL_JUDGING_SUMMARY.md.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--max-attempts", type=int, default=2)
    args = parser.parse_args()
    return run_final_judging(args.db, args.workspace, args.ollama_url,
                             args.model, args.timeout, args.max_attempts)


if __name__ == "__main__":
    raise SystemExit(main())
