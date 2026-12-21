#!/usr/bin/env python3
"""Report read-only Jarvis queue health as JSON; exit 1 when attention is needed."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from orchestration.local_queue import LocalTaskQueue


def build_report(queue: LocalTaskQueue, max_queue_age_seconds: int = 3600) -> dict[str, Any]:
    if max_queue_age_seconds < 1:
        raise ValueError("Maximum queue age must be at least one second")
    snapshot = queue.health_snapshot()
    reasons = []
    if snapshot["integrity"] != "ok":
        reasons.append("SQLite integrity check failed")
    if snapshot["expired_lease_count"]:
        reasons.append("One or more worker leases have expired")
    if snapshot["task_counts"]["failed"]:
        reasons.append("One or more tasks are in the failed terminal state")
    oldest_age = snapshot["oldest_queued_age_seconds"]
    if oldest_age is not None and oldest_age > max_queue_age_seconds:
        reasons.append("The oldest queued task exceeds the configured age limit")
    return {
        "status": "degraded" if reasons else "healthy",
        "reasons": reasons,
        "thresholds": {"max_queue_age_seconds": max_queue_age_seconds},
        **snapshot,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="orchestration/local_tasks.sqlite3")
    parser.add_argument("--max-queue-age-seconds", type=int, default=3600)
    args = parser.parse_args(argv)
    if args.max_queue_age_seconds < 1:
        parser.error("--max-queue-age-seconds must be at least 1")
    try:
        report = build_report(LocalTaskQueue(args.db), args.max_queue_age_seconds)
    except Exception as exc:
        print(json.dumps({
            "status": "error",
            "error": f"{type(exc).__name__}: {str(exc)[:300]}",
        }), file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "healthy" else 1


if __name__ == "__main__":
    raise SystemExit(main())
