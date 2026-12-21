#!/usr/bin/env python3
"""Run the ten-studio production pipeline with explicit QA gates and a report.

Requires ten statically valid contender packages and a fresh SQLite database.
Model-backed stages use the configured local Ollama instance. No cloud API is
used. Each stage stops the pipeline on failure and records its measured duration.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

from orchestration.local_queue import LocalTaskQueue
from scripts.validate_contender import validate_contender

STUDIOS = (
    "direction", "engineering", "worldbuilding", "art", "gameplay",
    "ai", "audio", "economy", "qa", "performance",
)
DEFAULT_REPORT = "workforce/PRODUCTION_PIPELINE_REPORT.json"


def _write_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_pipeline(
    db: str,
    workspace: str,
    ollama_url: str = "http://127.0.0.1:11434",
    model: str = "qwen2.5-coder:7b",
    timeout: int = 900,
    stage_timeout: int = 14400,
    max_revision_attempts: int = 3,
    run_judging: bool = True,
    command_runner: Callable[..., Any] = subprocess.run,
    validator: Callable[..., Any] = validate_contender,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    if timeout < 1 or stage_timeout < 1 or max_revision_attempts < 1:
        raise ValueError("timeouts and revision attempts must be positive")
    root = Path(workspace)
    queue = LocalTaskQueue(db)
    if queue.list_tasks():
        raise ValueError("Production pipeline requires a fresh, empty SQLite queue database")

    report_path = root / DEFAULT_REPORT
    report: dict[str, Any] = {
        "status": "running",
        "studios": list(STUDIOS),
        "model": model,
        "database": str(Path(db)),
        "stages": [],
        "started_at_epoch": time.time(),
        "honesty_note": (
            "AI peer review is not human playtesting. Automated browser and input "
            "simulation checks are not a target-hardware performance certification."
        ),
    }

    def save() -> None:
        _write_report(report_path, report)

    def run_stage(name: str, command: list[str]) -> None:
        started = clock()
        item: dict[str, Any] = {"name": name, "status": "running"}
        report["stages"].append(item)
        save()
        try:
            result = command_runner(
                command, capture_output=True, text=True,
                timeout=stage_timeout, check=False,
            )
            item["return_code"] = int(result.returncode)
            item["stdout_tail"] = str(result.stdout or "")[-3000:]
            item["stderr_tail"] = str(result.stderr or "")[-3000:]
            item["duration_seconds"] = round(max(0.0, clock() - started), 3)
            if result.returncode != 0:
                item["status"] = "failed"
                raise RuntimeError(
                    f"Pipeline stage {name} failed with exit code {result.returncode}: "
                    + str(result.stderr or result.stdout or "")[-1500:]
                )
            item["status"] = "passed"
            save()
        except subprocess.TimeoutExpired as exc:
            item["status"] = "timed_out"
            item["duration_seconds"] = round(max(0.0, clock() - started), 3)
            item["error"] = f"Stage exceeded {stage_timeout} seconds"
            save()
            raise RuntimeError(f"Pipeline stage {name} timed out") from exc
        except OSError as exc:
            item["status"] = "failed"
            item["duration_seconds"] = round(max(0.0, clock() - started), 3)
            item["error"] = f"{type(exc).__name__}: {exc}"
            save()
            raise RuntimeError(f"Could not start pipeline stage {name}: {exc}") from exc
        finally:
            if item["status"] == "running":
                item["status"] = "failed"
                item["duration_seconds"] = round(max(0.0, clock() - started), 3)
                save()

    try:
        preflight_started = clock()
        preflight = {"name": "static_package_preflight", "status": "running"}
        report["stages"].append(preflight)
        try:
            for studio in STUDIOS:
                validator(studio, root)
        except Exception as exc:
            preflight["status"] = "failed"
            preflight["error"] = f"{type(exc).__name__}: {exc}"
            preflight["duration_seconds"] = round(max(0.0, clock() - preflight_started), 3)
            save()
            raise
        preflight["status"] = "passed"
        preflight["duration_seconds"] = round(max(0.0, clock() - preflight_started), 3)
        save()

        common = [
            "--db", str(db), "--workspace", str(root),
            "--ollama-url", ollama_url, "--model", model, "--timeout", str(timeout),
        ]
        for studio in STUDIOS:
            run_stage(
                f"studio_workforce_{studio}",
                [sys.executable, "-m", "scripts.run_studio_team",
                 "--studio", studio, *common],
            )

        run_stage(
            "cross_studio_peer_review",
            [sys.executable, "-m", "scripts.run_peer_reviews", *common],
        )
        run_stage(
            "evidence_based_revision_and_qa",
            [sys.executable, "-m", "scripts.run_revision_round",
             *common, "--max-attempts", str(max_revision_attempts)],
        )
        if run_judging:
            run_stage(
                "evidence_labelled_final_judging",
                [sys.executable, "-m", "scripts.final_judging",
                 *common, "--max-attempts", "2"],
            )

        report["status"] = "completed"
        report["completed_at_epoch"] = time.time()
        report["duration_seconds"] = round(
            sum(stage.get("duration_seconds", 0.0) for stage in report["stages"]), 3
        )
        report["acceptance"] = {
            "static_preflight": "passed",
            "all_ten_studio_workforces": "passed",
            "cross_studio_reviews": "passed",
            "revision_and_automated_qa": "passed",
            "final_judging": "passed" if run_judging else "skipped_by_configuration",
            "human_playtesting": "not_performed",
            "target_hardware_performance": "not_certified",
        }
        save()
        return report
    except Exception as exc:
        report["status"] = "failed"
        report["completed_at_epoch"] = time.time()
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["duration_seconds"] = round(
            sum(stage.get("duration_seconds", 0.0) for stage in report["stages"]), 3
        )
        save()
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="fresh SQLite database for this pipeline run")
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--timeout", type=int, default=900, help="per-model-request timeout")
    parser.add_argument("--stage-timeout", type=int, default=14400)
    parser.add_argument("--max-revision-attempts", type=int, default=3)
    parser.add_argument("--skip-judging", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = run_pipeline(
            args.db, args.workspace, args.ollama_url, args.model, args.timeout,
            args.stage_timeout, args.max_revision_attempts, not args.skip_judging,
        )
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"pipeline failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
