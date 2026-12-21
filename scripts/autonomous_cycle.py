#!/usr/bin/env python3
"""Select the next incomplete studio and write an evidence-based status file."""
from __future__ import annotations

import argparse
from pathlib import Path

try:
    from scripts.validate_contender import validate_contender
except ImportError:
    from validate_contender import validate_contender

STUDIOS = (
    "direction", "engineering", "worldbuilding", "art", "gameplay",
    "ai", "audio", "economy", "qa", "performance",
)


def completed_studios(root: str | Path = "game/contenders") -> list[str]:
    completed = []
    for studio in STUDIOS:
        try:
            validate_contender(studio, root)
        except (OSError, ValueError):
            continue
        completed.append(studio)
    return completed


def next_studio(root: str | Path = "game/contenders") -> str:
    completed = set(completed_studios(root))
    return next((studio for studio in STUDIOS if studio not in completed), "complete")


def render_status(root: str | Path = "game/contenders") -> str:
    completed = completed_studios(root)
    pending = [studio for studio in STUDIOS if studio not in completed]
    lines = [
        "JARVIS STATUS",
        "==============",
        "",
    ]
    if pending:
        lines.extend([
            f"WORKING ON: Generating and validating the independent {pending[0]} studio contender.",
            f"ROUND 1: {len(completed)}/10 studio contenders pass static package validation.",
            f"NEXT: {pending[0]} is next; remaining studios: {', '.join(pending)}.",
            "",
            "COST: $0-only policy. Public GitHub-hosted standard runners and local runner inference only; no paid API or paid service is configured.",
            "",
            "HONEST STATUS: A passing package means required files and static checks only. It does not prove browser execution, playtesting, simulation, peer review, or revisions. The 500 specialist identities are registered role definitions, not 500 active agents.",
            "",
            "AUTONOMY: After a successful studio run, GitHub Actions immediately starts the next studio run. Runs are sequential and bounded; the chain stops when all ten first-round packages pass validation or a run fails.",
        ])
    else:
        lines.extend([
            "WORKING ON: Round 1 contender generation is complete; the next required phase is automated browser smoke testing, independent peer review, and evidence-based revision.",
            "ROUND 1: 10/10 studio contender packages pass static package validation.",
            "NEXT: Build and verify the playtest/review/revision cycle. This workflow does not claim those later phases are complete.",
            "",
            "COST: $0-only policy. No paid API or paid service is configured.",
            "",
            "HONEST STATUS: Static package validation is not browser execution, human playtesting, simulation, peer review, or revision. The 500 specialist identities are registered role definitions, not 500 active agents.",
            "",
            "AUTONOMY: The automatic first-round chain has stopped because all ten packages pass static validation. Browser playtesting, simulations, independent reviews, revisions, and judging must be implemented as later phases before Jarvis can be called complete.",
        ])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select", "write-status"))
    parser.add_argument("--root", default="game/contenders")
    parser.add_argument("--status-file", default="STATUS.txt")
    args = parser.parse_args()
    if args.action == "select":
        print(next_studio(args.root))
    else:
        Path(args.status_file).write_text(render_status(args.root), encoding="utf-8")
        print(f"Updated {args.status_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
