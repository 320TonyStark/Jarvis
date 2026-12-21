#!/usr/bin/env python3
"""Publish a simple-English, evidence-based Jarvis activity update."""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

try:
    from scripts.autonomous_cycle import completed_studios
except ImportError:
    from autonomous_cycle import completed_studios

STAGES = {
    "preparing": ("Getting ready", "Jarvis is preparing the next studio's work."),
    "installing_ai": ("Setting up the free AI model", "Jarvis is preparing the locally run AI model. No paid AI service is being used."),
    "generating": ("Creating the game", "The studio is asking its AI model to create the game idea, instructions, and playable files."),
    "retrying": ("Improving a failed attempt", "The first version did not pass a check. Jarvis is asking the studio to correct the problem and try again."),
    "repairing": ("Diagnosing and fixing a problem", "Jarvis is examining the last failure, sending the exact diagnostic to its AI worker, and preparing a corrected version to test again."),
    "checking_files": ("Checking the game files", "Jarvis is checking that the game has the files it needs and that its code is written correctly."),
    "browser_testing": ("Trying the game in a browser", "Jarvis is opening the game in Chromium, checking that it loads, looking for browser errors, and sending basic input."),
    "testing_factory": ("Checking Jarvis itself", "Jarvis is running its own automated checks to make sure the workshop has not broken."),
    "saving": ("Saving the studio's work", "Jarvis is saving the verified files and updating this status report."),
    "complete": ("Studio attempt finished", "This studio's package passed the checks that were actually run."),
    "failed": ("This attempt needs attention", "Jarvis could not finish this step. The workflow record will show the technical details; this status explains the situation in plain English."),
    "all_done": ("First-round submissions are ready", "All ten studios have packages that passed the current file checks. This does not mean the games have been browser-tested, reviewed, or judged."),
}

STUDIO_NAMES = {
    "direction": "Direction", "engineering": "Engineering",
    "worldbuilding": "Worldbuilding", "art": "Art",
    "gameplay": "Gameplay", "ai": "Living World and AI",
    "audio": "Audio", "economy": "Economy",
    "qa": "Quality Testing", "performance": "Performance",
}


def render(stage: str, studio: str, attempt: int, note: str, completed: int | None = None) -> str:
    if stage not in STAGES:
        raise ValueError("Unknown status stage")
    heading, explanation = STAGES[stage]
    studio_name = STUDIO_NAMES.get(studio, studio or "Not selected")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    if completed is None:
        completed = len(completed_studios())
    completed = max(0, min(10, completed))
    filled = round(completed * 20 / 10)
    progress_bar = "[" + "#" * filled + "-" * (20 - filled) + "]"
    progress_line = f"ROUND 1 PROGRESS: {progress_bar} {completed}/10 studios validated"
    lines = [
        "JARVIS — LIVE STATUS",
        "====================",
        "",
        f"LAST UPDATED: {now}",
        f"CURRENT ACTIVITY: {heading}",
        f"STUDIO: {studio_name}",
        progress_line,
    ]
    if attempt:
        lines.append(f"ATTEMPT: {attempt} of 5")
    lines += ["", explanation]
    if note:
        lines += ["", "LATEST UPDATE: " + note]
    lines += [
        "",
        "WHAT THIS MEANS: Jarvis is working through one studio at a time. This report updates at important steps; GitHub Actions shows the live step currently running.",
        "",
        "WHAT HAS NOT BEEN PROVEN: The browser smoke test only checks that the page opens, is not blank, accepts basic input, and reports no browser errors. It does not prove the game is fun, complete, bug-free, fully simulated, or independently reviewed.",
        "",
        "COST: The workflow is designed for $0 operation using free GitHub-hosted runners and local model inference. No paid AI API is configured.",
        "",
        "TEAM NOTE: The 500 specialist entries are registered job descriptions, not 500 independently running AI agents.",
        "",
        "NEXT: A failed contender check triggers a diagnose-and-repair attempt. After a successful studio run, GitHub Actions immediately starts the next studio. Repeated failures are recorded rather than hidden.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=sorted(STAGES), required=True)
    parser.add_argument("--studio", default="")
    parser.add_argument("--attempt", type=int, default=0)
    parser.add_argument("--note", default="")
    parser.add_argument("--completed", type=int, default=None, help="Validated first-round studios (auto-detected when omitted).")
    parser.add_argument("--status-file", default="STATUS.txt")
    args = parser.parse_args()
    report = render(args.stage, args.studio, args.attempt, args.note, args.completed)
    Path(args.status_file).write_text(report, encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## " + STAGES[args.stage][0] + "\n\n")
            stream.write(STAGES[args.stage][1] + "\n\n")
            stream.write(f"**Round 1 progress:** {completed}/10 studios passed package validation.\n\n")
            if args.studio:
                stream.write("**Studio:** " + STUDIO_NAMES.get(args.studio, args.studio) + "\n\n")
            if args.attempt:
                stream.write(f"**Attempt:** {args.attempt} of 5\n\n")
            if args.note:
                stream.write(args.note + "\n\n")
    print(STAGES[args.stage][0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
