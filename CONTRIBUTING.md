# Contributing and Operating Rules

## Task specification

Every task must include:
- Objective and user-visible outcome.
- Scope and explicit non-goals.
- Dependencies and affected interfaces/files.
- Acceptance criteria that can be verified.
- Test plan and expected evidence.
- Risk level and rollback plan for risky changes.

## Branch and review policy

- Use short-lived branches named `studio/task-id-short-description`.
- Keep commits focused and explain why, not just what.
- Never commit secrets, credentials, private user data, generated caches, or large unreviewed binaries.
- Require at least one independent review for code and architecture changes.
- Require QA verification for gameplay-affecting changes.
- Require performance review for changes affecting rendering, simulation, loading, or memory.
- Merge only when CI is green and all acceptance criteria are evidenced.

## Disagreement protocol

An agent may challenge a proposal with a concrete alternative, trade-offs, and evidence. The task owner must respond. Leads arbitrate within their studio; cross-studio conflicts escalate to Direction. No agent may mark its own disputed proposal as approved.

## Bug severity

- P0: data loss, security issue, release-blocking crash, or unusable core loop.
- P1: major gameplay/system failure with no reasonable workaround.
- P2: important defect with a workaround.
- P3: minor defect, polish, or low-impact issue.

Fix P0/P1 before adding nonessential features.

## Reporting

A completion report must state changed files, implementation summary, tests actually run, results, known limitations, and links to artifacts. Never say a test passed if it was not executed.
