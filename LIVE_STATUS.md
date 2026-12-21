# Jarvis live status

The simple-English status is published in the repository's root `STATUS.txt`.

- **Current activity** tells you what Jarvis is doing in ordinary language.
- **Studio** tells you which of the ten independent teams is working.
- **Attempt** shows which of up to five attempts is underway.
- **Round 1 progress bar** shows how many of the ten studio packages have passed validation; it is not the overall project-completion percentage.
- **Estimated time** is a broad planning range, not a countdown or a measured average.
- **Priority timeline** separates the active step, the next step, and later release gates.
- **Latest update** explains the most recent milestone.
- **What has not been proven** explains the limits of automated browser checks.

The initial time ranges are planning estimates. Model download speed, inference time, runner availability, and repair attempts can change them. They should be replaced with measured stage averages once enough run history exists.

The status file is updated and pushed at important workflow milestones, including model setup, game generation, file checking, Chromium browser smoke testing, factory tests, saving, and failures. This is milestone-based live reporting, not a second-by-second activity stream. For the step that is running right now, open the GitHub Actions run linked below; its step names and summary are written in plain English too.

[Open Jarvis workflow runs](https://github.com/320TonyStark/Jarvis/actions/workflows/jarvis-autonomy.yml)

## Honest scope

This status reporter does not make the game factory more capable by itself. The workflow generates one studio package per run and checks required files, JavaScript syntax, a Chromium browser smoke test, and repository tests. After all ten packages pass, studio leads perform cross-studio file reviews. The revision stage then uses each studio's team decision and incoming peer review to request actual code/document updates; each revised package is rechecked for required files, JavaScript syntax, and Chromium browser smoke behavior. These checks are stronger than a file-only review but are not full gameplay simulations or human playtests. After revision, the workflow runs a repeatable browser-input soak and records headless timing diagnostics, then produces evidence-labelled provisional AI scorecards using the shared weighted rubric. Headless timing is not a 60 FPS certification. Human playtests, deeper game-specific simulation, target-hardware benchmarking, and final human judging remain unfinished.

The system remains designed around the $0 constraint: no paid model API or paid hosting is introduced by this status feature.
