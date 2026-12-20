# Hybrid Agent Factory Setup

## Decision

Use a hybrid architecture:
- Cloud: coordinator, durable task queue, agent workers, model/API calls, artifact storage, CI orchestration.
- Local workstation: developer control panel, local game-engine builds, interactive playtesting, profiling, and optional worker capacity.
- GitHub (this repository): source of truth for specifications, code, review records, issues, and releases.

This document is infrastructure scaffolding. It does not mean agents are running or games have been built.

## Competition shape

- 500 registered agent roles.
- 10 independent contender teams, 50 roles per team.
- Each team owns a separate workspace and game prototype.
- Start with a small configurable worker pool (for example, 2–4 workers), then scale only after reliability, quality, and spending controls are proven.
- Do not require 500 simultaneous model calls. Registered roles can be scheduled as needed.

## Architecture

```text
GitHub / Jarvis
      |
      v
Cloud coordinator ---- durable task queue + database
      |                         |
      v                         v
Policy / budget gate       run history + shared metadata
      |
      v
Configurable cloud worker pool ---- model API
      |
      +---- team workspaces / isolated branches
      |
      +---- build & test runners
      |
      v
Artifacts, logs, test evidence, metrics
      |
      v
Peer-review scheduler ---- ten contender teams
      |
      v
Evidence-based comparison report

Local workstation:
- clone Jarvis
- install chosen game engine(s) and SDK/tooling
- run local validation and game builds
- playtest and profile builds
- sync source and evidence through GitHub
```

## Phase 0 — prerequisites

1. A GitHub account with access to this repository.
2. A computer with Git and Python 3.10+ for repository validation.
3. A cloud account owned and managed by an adult if paid services are used. Configure billing alerts and hard spending limits before enabling model calls or compute.
4. An API project/key for the selected model provider, stored only in the cloud secret manager or local environment. Never commit secrets to GitHub or paste them into issues.
5. A cloud environment capable of running isolated containers or equivalent sandboxed jobs.

## Phase 1 — local workstation

1. Install Git.
2. Clone this repository:
   `git clone https://github.com/320TonyStark/Jarvis.git`
3. Enter the repository:
   `cd Jarvis`
4. Run existing project checks:
   `python scripts/validate_project.py`
   `python -m unittest discover -s tests -v`
5. Install a game engine only after the contender teams' concepts establish their needs. Avoid forcing all ten teams into one engine if their designs genuinely require different tools.
6. Keep each prototype under `game/contenders/<team-id>/`.

## Phase 2 — cloud foundation

Build these services before launching agent teams:
- Coordinator API: accepts work requests and tracks competition stage.
- Durable queue: stores pending, leased, completed, failed, and cancelled tasks.
- Database: stores agent role, team, task, dependencies, status, run ID, budget, and evidence references.
- Worker pool: runs a limited number of isolated agent jobs concurrently.
- Secret manager: injects model credentials at runtime; never expose them to agent prompts or repository files.
- Artifact store: saves build outputs, logs, screenshots, test reports, and profiling results.
- Observability: records task duration, token/cost usage, failures, retries, build IDs, and test outcomes.
- GitHub integration: workers use scoped credentials and isolated branches or worktrees; merge only through review.
- Approval gate: require explicit human approval for spending-limit changes, public releases, destructive repository operations, or permission changes.

## Phase 3 — agent execution rules

Every task must have:
- a unique task ID and assigned team/role;
- a clear input, expected output, and acceptance criteria;
- a time, token, and monetary budget;
- a workspace boundary;
- a timeout and retry limit;
- a recorded run ID and logs;
- a final status and artifact/evidence links.

Workers must not:
- commit secrets;
- edit another contender's workspace without an assigned review task;
- claim tests or simulations ran without logs;
- merge their own final work without review;
- access unrelated personal files or accounts;
- make purchases or change cloud billing settings.

## Phase 4 — staged rollout

1. **Smoke test:** one coordinator and one worker complete a harmless repository task.
2. **Team pilot:** one team produces a small playable prototype and evidence-backed test report.
3. **Ten-team launch:** all ten teams work independently in separate workspaces.
4. **Simulation:** run deterministic automated tests and seeded scenarios; preserve logs and environment details.
5. **Peer review:** assign at least two independent reviews per contender, using actual builds where possible.
6. **Revision:** teams respond to feedback and rerun affected tests.
7. **Comparison:** score only supported claims; label missing evidence Unknown.
8. **Scale:** increase concurrency gradually if the system remains stable and within its approved budget.

## Acceptance gates

The factory is not considered operational until:
- a worker can receive and complete a queued task;
- task state survives coordinator restart;
- workspaces are isolated;
- secrets are not present in logs or commits;
- timeouts, retries, and cancellation work;
- a prototype can be built and launched in a documented environment;
- automated tests produce saved, repeatable evidence;
- cost and concurrency limits are enforced;
- a peer review can be assigned and recorded.

## Current status

Planning only. No cloud account, model API key, worker service, game engine, or local workstation has been configured by this document. No agents are currently claimed to be running. The next implementation step is to build and validate the smallest coordinator/worker vertical slice before scaling.
