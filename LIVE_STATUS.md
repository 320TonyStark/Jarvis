# Jarvis live status

The simple-English status is published in the repository's root `STATUS.txt`.

- **Current activity** tells you what Jarvis is doing in ordinary language.
- **Studio** tells you which of the ten independent teams is working.
- **Attempt** shows which of up to five attempts is underway.
- **Latest update** explains the most recent milestone.
- **What has not been proven** prevents file checks from being mistaken for real gameplay testing.

The status file is updated and pushed at important workflow milestones, including model setup, game generation, file checking, Chromium browser smoke testing, factory tests, saving, and failures. This is milestone-based live reporting, not a second-by-second activity stream. For the step that is running right now, open the GitHub Actions run linked below; its step names and summary are written in plain English too.

[Open Jarvis workflow runs](https://github.com/320TonyStark/Jarvis/actions/workflows/jarvis-autonomy.yml)

## Honest scope

This status reporter does not make the game factory more capable by itself. The current workflow generates one studio package per run and checks required files, JavaScript syntax, a Chromium browser smoke test, and repository tests. Browser smoke testing is limited to page loading, nonblank content, basic input, and browser errors. The current workflow runs an automated Chromium smoke test for each contender, checking that it opens, is not blank, accepts basic input, and reports no browser errors. This is not a full gameplay simulation or human playtest. Richer simulations, cross-studio peer review, revision rounds, and final judging must be implemented and evidenced separately before Jarvis can claim those stages are complete.

The system remains designed around the $0 constraint: no paid model API or paid hosting is introduced by this status feature.
