# Local Queue Vertical Slice

## Purpose

This is the first executable infrastructure component for the hybrid factory. It
provides a persistent SQLite queue with atomic task claims, idempotent task keys, expiring and renewable leases, worker ownership checks, retry limits, and JSON results.

**It is not an AI agent runtime.** It does not call a model, generate code, run a
game engine, or simulate a contender. It is a foundation that a future isolated
worker can consume.

## Requirements

- Python 3.10+
- No third-party packages

## Run tests

From the repository root:

```bash
python -m unittest discover -s tests -v
```

## Start the game competition

```bash
python orchestration/swarm_coordinator.py seed
python orchestration/swarm_coordinator.py status
```

The scheduler validates all 500 registry identities and idempotently creates one independent task for each of the ten studios.

## Try the queue

```bash
python orchestration/local_queue.py add "Check the pilot workspace" --payload '{"team":"pilot"}'
python orchestration/local_queue.py claim local-worker-1
python orchestration/local_queue.py list
```

The claim command prints the task ID. Complete it by passing that ID:

```bash
python orchestration/local_queue.py finish TASK_ID local-worker-1 --result '{"verified":true}'
```

The default database is `orchestration/local_tasks.sqlite3`. It is runtime
state and should not be committed. Use `--db /path/to/test.sqlite3` for
isolated runs.

## Current limits

- Single-machine SQLite queue; not a distributed cloud queue.
- Workers renew active leases while long-running inference is in progress.
- No model provider, worker sandbox, GitHub write integration, or secrets manager.
- The CLI is intended for smoke tests and manual operation.
- A worker must only mark tasks complete after producing real evidence.

## Next acceptance work

1. Add cooperative cancellation and structured audit events.
2. Add task schema validation and explicit studio/role routing.
3. Add process-level contention and crash-recovery tests.
4. Add a safe artifact-review and acceptance pipeline.
