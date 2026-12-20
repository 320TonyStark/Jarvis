# Orchestration Protocol

Jarvis now has an executable local scheduling slice for the ten independent game-contender teams. It uses a durable SQLite queue and a single local Ollama worker. It does not create ten concurrent model processes or pretend that 500 registered role identities are active agents.

## Start the ten-team first round

From the repository root, with Python 3.10+:

```bash
python orchestration/swarm_coordinator.py seed
python orchestration/swarm_coordinator.py status
```

The seed command validates the registry (ten studios, 50 registered identities per studio), then idempotently queues one independent contender task per studio. Running it again does not duplicate those ten tasks.

Each task includes the studio-specific interpretation prompt, lead identity, team roster IDs, required prototype/design/test-plan files, and the no-cost/no-fabricated-evidence rules.

## Run the local worker

1. Start Ollama on the same machine as Jarvis and install a model that fits available hardware.
2. Run one worker:

```bash
python orchestration/ai_worker.py --max-tasks 1
```

To keep it polling the queue:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0
```

The worker renews its lease during long inference, validates the returned JSON package, rejects unsafe paths and oversized files, and writes artifacts only inside `game/contenders/<studio-id>/`. It never executes generated code. Invalid output is retried once; after that it becomes failed.

## Current worker contract

Input: task ID, studio, scope, acceptance criteria, registered role roster, constraints, and required files.

Output: a JSON package containing a summary and 1–12 complete relative-path files. The worker persists the files and records artifact paths and byte counts in the queue.

## Scheduling safeguards

- Bounded concurrency: one local worker by default.
- Atomic SQLite task claims and unique idempotency keys.
- Lease expiry and periodic renewal; stale workers cannot settle reassigned tasks.
- Bounded retries and task ownership checks.
- Artifact path, symlink, file-size, and total-package validation.
- Generated files are not executed or automatically committed.
- No hosted inference, API keys, paid compute, or remote model endpoints.
- Peer reviews and final comparison are a later phase; do not invent them before contender artifacts exist.

## Evidence boundary

Queueing ten tasks is evidence of scheduling only. It is not evidence that ten agents ran, that Ollama was available, that a game was generated, or that a prototype passed tests. Worker runs, files, tests, simulations, and human playtests must be recorded separately.
