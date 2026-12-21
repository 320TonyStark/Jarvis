"""Turn bounded browser/runtime failures into auditable specialist work.

This intake only queues analysis; it never executes code or claims a fix.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

MAX_REPORT_BYTES = 12_000
ALLOWED_FIELDS = {"source", "message", "stack", "model", "user_agent", "url", "timestamp"}
SAFE_CONTEXT = [
    "site/index.html",
    "site/sw.js",
    "site/smoke-test.mjs",
    "orchestration/ai_worker.py",
    "orchestration/README.md",
]


def normalize_diagnostic(report: Any) -> dict[str, str]:
    if not isinstance(report, dict):
        raise ValueError("diagnostic report must be an object")
    if set(report) - ALLOWED_FIELDS:
        raise ValueError("diagnostic report contains unsupported fields")
    result: dict[str, str] = {}
    for key in ALLOWED_FIELDS:
        value = report.get(key, "")
        if value is None:
            value = ""
        if not isinstance(value, str):
            raise ValueError(f"{key} must be text")
        value = value.strip()
        limit = 5000 if key == "stack" else 1200
        if len(value) > limit:
            raise ValueError(f"{key} exceeds {limit} characters")
        # Strip URL query/fragment to avoid accidentally recording tokens.
        if key == "url" and value:
            value = value.split("?", 1)[0].split("#", 1)[0][:500]
        result[key] = value
    if not result["message"]:
        raise ValueError("diagnostic message is required")
    encoded = json.dumps(result, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_REPORT_BYTES:
        raise ValueError("diagnostic report exceeds 12 KB")
    return result


def enqueue_diagnostic(queue: Any, report: Any) -> dict[str, Any]:
    """Queue independent runtime and QA reviews with stable deduplication."""
    normalized = normalize_diagnostic(report)
    fingerprint = hashlib.sha256(
        json.dumps(normalized, sort_keys=True).encode("utf-8")
    ).hexdigest()[:20]
    common = {
        "diagnostic_report": normalized,
        "requested_operations": ["analyze", "review", "write_test_plan"],
        "worker_permissions": ["artifact_write"],
        "context_files": SAFE_CONTEXT,
        "risk_level": "medium",
        "acceptance_criteria": [
            "Separate evidence from hypotheses.",
            "Identify likely root causes and confidence.",
            "Recommend a minimal reversible fix.",
            "Specify a reproducible regression test.",
            "Do not claim execution or device verification."
        ],
    }
    tasks = []
    for studio, agent_id, deliverable, title in (
        ("engineering", "runtime-specialist", "RUNTIME_DIAGNOSIS.md",
         "Diagnose browser AI runtime failure"),
        ("qa", "qa-specialist", "REGRESSION_TEST_PLAN.md",
         "Design regression tests for browser AI failure"),
    ):
        payload = {
            **common,
            "studio": studio,
            "team_id": studio,
            "agent_id": agent_id,
            "agent_role": "runtime failure analyst" if studio == "engineering" else "quality assurance analyst",
            "required_deliverables": [deliverable],
            "objective": "Analyze the supplied runtime diagnostic and explicit project context.",
            "scope": "Read-only analysis and test planning. Do not modify protected infrastructure.",
        }
        task_id = queue.enqueue(
            title,
            payload,
            dedupe_key=f"runtime-diagnostic:{fingerprint}:{studio}",
        )
        tasks.append({"task_id": task_id, "studio": studio, "deliverable": deliverable})
    return {"status": "queued", "fingerprint": fingerprint, "tasks": tasks}
