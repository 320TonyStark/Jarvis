#!/usr/bin/env python3
"""Publish a simple-English, evidence-based Jarvis activity update."""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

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

# Initial planning ranges. These are deliberately labelled estimates until
# enough completed runs exist to calculate reliable stage-specific averages.
STAGE_ESTIMATES = {
    "preparing": "about 1–3 minutes",
    "installing_ai": "about 5–25 minutes (model download can vary a lot)",
    "generating": "about 10–45 minutes",
    "retrying": "about 5–30 minutes",
    "repairing": "about 5–30 minutes",
    "checking_files": "about 1–3 minutes",
    "browser_testing": "about 1–5 minutes",
    "testing_factory": "about 1–3 minutes",
    "saving": "about 1–3 minutes",
    "complete": "finished for this studio",
    "failed": "paused; no finish estimate until the problem is resolved",
    "all_done": "first round finished; later phases still remain",
}

STUDIO_NAMES = {
    "direction": "Direction", "engineering": "Engineering",
    "worldbuilding": "Worldbuilding", "art": "Art",
    "gameplay": "Gameplay", "ai": "Living World and AI",
    "audio": "Audio", "economy": "Economy",
    "qa": "Quality Testing", "performance": "Performance",
}

def priority_timeline(stage: str) -> str:
    if stage == "all_done":
        now = "First-round package validation is complete."
        next_step = "Build repeatable gameplay simulations and deeper browser playtests."
    elif stage == "failed":
        now = "Resolve the current failure and preserve the diagnostic."
        next_step = "Retry the affected studio within the existing attempt limit."
    else:
        now = "Finish the active studio's generation, repair, and checks."
        next_step = "Move to the next studio and repeat the same validation process."
    return "\n".join([
        "PRIORITY TIMELINE",
        "1. NOW — " + now,
        "2. NEXT — " + next_step,
        "3. AFTER ROUND 1 — Run deeper gameplay simulations and independent cross-studio reviews.",
        "4. THEN — Revise contenders using test and review evidence.",
        "5. FINAL — Compare the revised contenders and document the judging results.",
        "Note: later phases are planned priorities, not work currently proven to be running.",
    ])

def render(stage: str, studio: str, attempt: int, note: str) -> str:
    if stage not in STAGES:
        raise ValueError("Unknown status stage")
    heading, explanation = STAGES[stage]
    studio_name = STUDIO_NAMES.get(studio, studio or "Not selected")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "JARVIS — LIVE STATUS",
        "====================",
        "",
        f"LAST UPDATED: {now}",
        f"CURRENT ACTIVITY: {heading}",
        f"STUDIO: {studio_name}",
    ]
    if attempt:
        lines.append(f"ATTEMPT: {attempt} of 5")
    lines += [
        "",
        explanation,
        "",
        "ESTIMATED TIME FOR THIS ACTIVITY: " + STAGE_ESTIMATES[stage],
        "Estimate note: these are broad planning ranges, not live countdowns or measured averages. Model download speed, model response time, and repairs can change them.",
        "",
        priority_timeline(stage),
    ]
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
    parser.add_argument("--status-file", default="STATUS.txt")
    args = parser.parse_args()
    report = render(args.stage, args.studio, args.attempt, args.note)
    Path(args.status_file).write_text(report, encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## " + STAGES[args.stage][0] + "\n\n")
            stream.write(STAGES[args.stage][1] + "\n\n")
            stream.write("**Estimated time for this activity:** " + STAGE_ESTIMATES[args.stage] + "\n\n")
            stream.write("**Priority timeline**\n\n" + priority_timeline(args.stage) + "\n\n")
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
