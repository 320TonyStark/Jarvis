# Jarvis live status

The simple-English status is published in the repository's root `STATUS.txt`.

- **Current activity** tells you what Jarvis is doing in ordinary language.
- **Studio** tells you which of the ten independent teams is working.
- **Attempt** shows which of up to five attempts is underway.
- **Estimated time** gives a broad planning range for the current activity. It is not a countdown or a guaranteed finish time.
- **Priority timeline** separates the active task, the next task, and later planned phases.
- **Latest update** explains the most recent milestone.
- **What has not been proven** explains the limits of automated browser checks.

The initial time ranges are conservative planning estimates, not measured averages. Model download speed, model response time, runner availability, and repair attempts can change them. They should be replaced with measured stage-specific averages once enough completed run history is available.

The status file is updated and pushed at important workflow milestones, including model setup, game generation, file checking, Chromium browser smoke testing, factory tests, saving, and failures. This is milestone-based live reporting, not a second-by-second activity stream. For the step that is running right now, open the GitHub Actions run linked below; its step names and summary are written in plain English too.

[Open Jarvis workflow runs](https://github.com/320TonyStark/Jarvis/actions/workflows/jarvis-autonomy.yml)

## Priority order

1. Finish the active studio's current generation, repair, and checks.
2. Continue to the next studio and repeat the current validation process.
3. After first-round submissions, implement deeper gameplay simulations and independent cross-studio reviews.
4. Revise contenders using recorded test and review evidence.
5. Compare the revised contenders and document final judging.

Later phases are planned priorities, not claims that those phases are already running.

## Honest scope

This status reporter does not make the game factory more capable by itself. The current workflow generates one studio package per run and checks required files, JavaScript syntax, a Chromium browser smoke test, and repository tests. The browser check confirms page loading, nonblank content, basic keyboard input, and the absence of reported browser errors. It is not a full gameplay simulation or human playtest. Richer simulations, cross-studio peer review, revision rounds, and final judging must be implemented and evidenced separately before Jarvis can claim those stages are complete.

The system remains designed around the $0 constraint: no paid model API or paid hosting is introduced by this status feature.
