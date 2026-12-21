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
    "collaborating": ("Specialists are collaborating", "Four specialist helpers are making separate contributions. The studio lead will combine their recommendations into a coordinated team decision."),
    "peer_review": ("Studios are reviewing one another", "Each studio lead is reviewing another studio's contender and writing an evidence-based peer review. This is a review of the supplied files, not a claim of human playtesting."),
    "revising": ("Applying review feedback", "Jarvis is using the completed team decisions and independent peer reviews to make real changes to each contender, then rechecking the revised game."),
    "judging": ("Comparing the revised contenders", "Jarvis is preparing an evidence-based comparison. Design-only claims are not treated as verified gameplay or performance results."),
    "revisions_complete": ("Review feedback has been applied", "All ten contenders passed the revision checks that actually ran. Final comparative judging and deeper gameplay simulation are still separate, unfinished stages."),
    "final_review_complete": ("Provisional scorecards are ready", "All ten revised contenders have evidence-labelled AI scorecards and a weighted comparison. Human playtesting, target-hardware performance certification, and final production integration are still required."),
    "retrying": ("Improving a failed attempt", "The first version did not pass a check. Jarvis is asking the studio to correct the problem and try again."),
    "repairing": ("Diagnosing and fixing a problem", "Jarvis is examining the last failure, sending the exact diagnostic to its AI worker, and preparing a corrected version to test again."),
    "checking_files": ("Checking the game files", "Jarvis is checking that the game has the files it needs and that its code is written correctly."),
    "browser_testing": ("Trying the game in a browser", "Jarvis is opening the game in Chromium, checking that it loads, looking for browser errors, and sending basic input."),
    "testing_factory": ("Checking Jarvis itself", "Jarvis is running its own automated checks to make sure the workshop has not broken."),
    "saving": ("Saving the studio's work", "Jarvis is saving the verified files and updating this status report."),
    "complete": ("Studio attempt finished", "This studio's package passed the checks that were actually run."),
    "failed": ("This attempt needs attention", "Jarvis could not finish this step. The workflow record will show the technical details; this status explains the situation in plain English."),
    "all_done": ("First-round submissions and peer reviews are ready", "All ten studios passed the current package checks and the independent lead-to-lead peer-review cycle completed. This does not mean the games have been fully simulated, revised, or finally judged."),
}

STAGE_ESTIMATES = {
    "preparing": "about 1–3 minutes",
    "installing_ai": "about 5–25 minutes; model downloads vary",
    "generating": "about 10–45 minutes",
    "collaborating": "about 15–45 minutes",
    "peer_review": "about 20–60 minutes",
    "revising": "about 30–120 minutes for all ten contenders",
    "judging": "about 15–45 minutes for all ten scorecards",
    "revisions_complete": "finished for this stage",
    "final_review_complete": "provisional AI judging finished; human checks remain",
    "retrying": "about 5–30 minutes",
    "repairing": "about 5–30 minutes",
    "checking_files": "about 1–3 minutes",
    "browser_testing": "about 1–5 minutes",
    "testing_factory": "about 1–3 minutes",
    "saving": "about 1–3 minutes",
    "complete": "finished for this studio",
    "failed": "paused; no finish estimate until the problem is resolved",
    "all_done": "first-round validation finished; later phases remain",
}


def priority_timeline(stage: str) -> str:
    if stage == "failed":
        now = "Resolve the recorded failure without hiding its diagnostic."
        next_step = "Retry the affected stage within its attempt limit."
    elif stage in {"revising", "revisions_complete"}:
        now = "Apply review feedback and recheck revised contenders."
        next_step = "Run provisional evidence-labelled judging."
    elif stage == "judging":
        now = "Compare revised contenders against the shared weighted rubric."
        next_step = "Human playtests and target-hardware performance benchmarks."
    elif stage == "final_review_complete":
        now = "Review the provisional scorecards and evidence gaps."
        next_step = "Choose a production direction, then build and test a real vertical slice."
    elif stage == "all_done":
        now = "First-round packages and peer reviews are complete."
        next_step = "Apply review feedback, then judge revised contenders."
    else:
        now = "Finish the active studio's generation, repair, and checks."
        next_step = "Continue to the next studio, then run the review and revision phases."
    return "\n".join([
        "PRIORITY TIMELINE",
        "1. NOW — " + now,
        "2. NEXT — " + next_step,
        "3. AFTER THAT — Build a production vertical slice and run deeper game-specific tests.",
        "4. RELEASE GATE — Human playtesting and target-hardware performance certification.",
        "Note: future stages are priorities, not claims that they are already running.",
    ])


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
    progress_line = f"ROUND 1 PROGRESS: [" + "#" * filled + "-" * (20 - filled) + f"] {completed}/10 studios validated"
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
    lines += [
        "",
        explanation,
        "",
        "ESTIMATED TIME FOR THIS ACTIVITY: " + STAGE_ESTIMATES[stage],
        "Estimate note: these are broad planning ranges, not measured averages or a countdown. Model downloads, inference speed, runner availability, and repairs can change them.",
        "",
        priority_timeline(stage),
    ]
    if note:
        lines += ["", "LATEST UPDATE: " + note]
    lines += [
        "",
        "WHAT THIS MEANS: Jarvis is working through one studio at a time. This report updates at important steps; GitHub Actions shows the live step currently running.",
        "",
        "WHAT HAS NOT BEEN PROVEN: The browser smoke test only checks that the page opens, is not blank, accepts basic input, and reports no browser errors. Peer reviews inspect submitted files but do not prove the game is fun, complete, bug-free, fully simulated, or human-playtested.",
        "",
        "COST: The workflow is designed for $0 operation using free GitHub-hosted runners and local model inference. No paid AI API is configured.",
        "",
        "TEAM NOTE: Each studio cycle activates four specialist identities and one lead as separate model tasks. The other registered identities are not all running simultaneously; this is a bounded, sequential workforce, not 500 parallel agents.",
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
    parser.add_argument("--completed", type=int, default=None,
                        help="Validated first-round studios; auto-detected when omitted.")
    parser.add_argument("--status-file", default="STATUS.txt")
    args = parser.parse_args()
    report = render(args.stage, args.studio, args.attempt, args.note, args.completed)
    Path(args.status_file).write_text(report, encoding="utf-8")
    completed_count = max(0, min(10, args.completed if args.completed is not None else len(completed_studios())))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## " + STAGES[args.stage][0] + "\n\n")
            stream.write(STAGES[args.stage][1] + "\n\n")
            stream.write(f"**Round 1 progress:** {completed_count}/10 studios validated.\n\n")
            stream.write("**Estimated time:** " + STAGE_ESTIMATES[args.stage] + "\n\n")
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
