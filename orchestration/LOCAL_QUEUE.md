# Durable Task Queue — Current Implementation

## Purpose

Jarvis uses a dependency-free SQLite queue for task submission, atomic worker claims,
leases, heartbeats, retries, idempotent enqueue keys, and JSON results. The
`orchestration/ai_worker.py` process consumes queued tasks and calls a local Ollama
model through its HTTP API. This is an implemented local execution path, not a
distributed cloud queue.

## Requirements

- Python 3.10+
- SQLite (included with Python)
- Ollama only when running model-backed tasks

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Queue commands

```bash
python orchestration/local_queue.py add "Example task" --payload '{"team_id":"art"}'
python orchestration/local_queue.py claim worker-1
python orchestration/local_queue.py cancel TASK_ID operator --reason "No longer needed"
python orchestration/local_queue.py list
```

A worker should use the Python API to renew its lease and settle the task. The
AI worker already maintains a heartbeat while inference is running.

## Reliability behavior

- SQLite transactions use `BEGIN IMMEDIATE` for task claims and settlement.
- A unique optional deduplication key makes enqueue idempotent.
- Claims are leased to one worker at a time.
- A heartbeat can renew a live lease; an expired lease cannot be renewed.
- Expired leases are returned to the queue on the next claim.
- A worker whose lease has expired cannot complete or fail the task.
- Queued or leased tasks can be cancelled; cancellation revokes the active lease and is recorded in event history.
- If cancellation occurs during model inference, the worker checks its lease before writing output and discards the generated package. The in-flight model request itself may continue until it returns or times out.
- Existing queue databases are migrated to support the cancelled terminal state.
- Retry attempts are bounded by the caller's maximum-attempt setting.
- Queue state survives process restarts when the same database file is reused.
- Append-only task events record enqueue, lease, renewal, expiry, retry, failure, and completion transitions.
- Event history can be retrieved with `LocalTaskQueue.list_events()`.
- A task's current status, result, and error can be retrieved by ID with `LocalTaskQueue.get_task()`.

## Important deployment boundary

The default database is `orchestration/local_tasks.sqlite3`. A database on a
GitHub-hosted runner is ephemeral unless explicitly persisted. The current
GitHub Actions workflows do not provide a continuously running coordinator,
shared multi-run database, or permanent worker service. This queue must not be
described as a cloud-durable distributed service.

No paid database, hosted model API, or paid service is required for local use.
GitHub-hosted runner minutes and free model inference capacity remain finite.

## Remaining production work

1. Choose and verify a $0-compatible persistence and worker-hosting design, or
   explicitly accept bounded GitHub Actions runs and their finite quotas.
2. Add cross-process integration tests for restart, lease expiry, and contention.
3. Add authenticated task submission and result retrieval at the MCP boundary.
4. Add task cancellation, audit events, and structured task schema validation.
5. Add operational monitoring for queue age, retries, worker health, and dead letters.
