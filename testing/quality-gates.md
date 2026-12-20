# Quality Gates

## Repository gate
- Registry parses as JSON.
- Exactly 500 unique agent IDs exist.
- Exactly ten studios exist with 50 agents each.
- Every agent has required identity, studio, specialization, and status fields.
- Documentation and CI workflow exist.

## Code gate
- Formatting/lint checks pass.
- Unit tests pass.
- Static analysis has no unresolved critical findings.
- No secrets or generated artifacts are committed.
- Interfaces and migration impact are documented.

## Game gate (once an engine project exists)
- Clean checkout can build from documented steps.
- Core controls and camera work on supported input devices.
- Player/world collision and navigation are stable.
- Save/load and scene transitions are tested where applicable.
- No known P0/P1 defects.
- Representative gameplay loop can be completed.
- QA records platform, build hash, steps, expected/actual results, and evidence.

## Release gate
- CI green on the release candidate.
- Regression suite passes.
- Crash and memory review complete.
- Performance report recorded on declared reference hardware.
- Accessibility/usability checklist reviewed.
- Human release approval recorded.

A gate is not passed until its checks have actually run and results are retained.
