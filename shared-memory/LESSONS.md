# Verified Engineering Lessons

## L-001 — Serialize cancellation against artifact publication
- Date: 2026-12-21
- Finding: checking a task lease and then writing files outside the queue transaction leaves a race in which cancellation can revoke ownership during publication.
- Resolution: PR #86 added a queue transaction that validates ownership, performs bounded local artifact publication, and records completion as one serialized operation.
- Evidence: `LocalTaskQueue.finish_with_action()` and `test_cancel_during_artifact_persistence_is_serialized_with_completion`.

## L-002 — Bind the desktop socket before starting its worker
- Date: 2026-12-21
- Finding: starting the background worker before binding the HTTP port can leave an orphan worker if the port is already occupied.
- Resolution: PR #87 binds the server first and closes it if worker startup fails.
- Evidence: desktop startup regression tests in `tests/test_desktop_app.py`.

## L-003 — Treat contender evidence as untrusted local input
- Date: 2026-12-21
- Finding: reading fixed evidence filenames without symlink checks can pull files from outside the contender workspace into model prompts.
- Resolution: PR #88 added bounded, symlink-rejecting reads for specialist, lead-synthesis, and peer-review evidence.
- Evidence: `_read_evidence_file()` and symlink regression tests in `tests/test_agent_workforce.py`.

## L-004 — CI is not hardware acceptance
- Date: 2026-12-21
- Finding: passing Python tests and installer builds does not prove clean installation, Chromebook PWA behavior, local model performance, or long-session stability.
- Resolution: keep device acceptance as an explicit V1.2 release gate and record PASS, FAIL, or NOT TESTED with device/software details.
- Evidence: `V1_2_RELEASE_PLAN.md` and `BETA_TESTING_V1_2.md`.
