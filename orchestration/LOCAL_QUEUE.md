# Durable Task Queue — Current Implementation

## Purpose

Jarvis uses a dependency-free SQLite queue for task submission, atomic worker
claims, leases, heartbeats, retries, idempotent enqueue keys, cancellation,
append-only lifecycle events, and JSON results. The AI worker consumes queued
tasks and calls a local Ollama model through its HTTP API. This is an implemented
local execution path, not a distributed cloud queue.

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

A worker uses the Python API to renew its lease and settle the task. The AI
worker maintains a heartbeat while inference is running and always stops that
heartbeat during graceful exception/interruption handling. If the process is
terminated without cleanup, the lease expires and a fresh worker can reclaim
the task from the same database.

## Supplying project context to a worker

Workers do not have general-purpose repository browsing or shell access. By
default, every task receives a bounded read-only project briefing from
`README.md`, `ENGINE_DECISION.md`, `GAME_FACTORY_PLAN.md`, and
`orchestration/agent_workforce.py`. This works for CLI and MCP submissions
without requiring the caller to configure context files.

A task can override the defaults with a small list of project-relative source
files, or use an explicit empty list for no project excerpts:

```bash
python orchestration/local_queue.py add "Document the worker accurately" --payload '{"context_files":["orchestration/ai_worker.py","orchestration/LOCAL_QUEUE.md"]}'
```

The worker includes those excerpts in its model prompt as untrusted reference
material. It uses them to ground claims about existing behavior and must mark
unsupported details as unknown. Context is limited to 8 text files, 12 KB per
file, and 36 KB total. Paths must remain inside the project; symbolic links,
environment files, credentials, virtual environments, dependency folders, and
unsupported/binary file types are rejected. Do not put secrets in task payloads.

## MCP integration

The local stdio bridge is implemented in `orchestration/mcp_server.py`.
See [MCP_SERVER.md](MCP_SERVER.md) for client setup and tool descriptions.
The MCP process and worker must use the same database file. MCP submission
queues work but does not execute it.

## Reliability behavior

- SQLite transactions use `BEGIN IMMEDIATE` for task claims and settlement.
- A unique optional deduplication key makes enqueue idempotent.
- Claims are leased to one worker at a time.
- A heartbeat can renew a live lease; an expired lease cannot be renewed.
- Expired leases are returned to the queue on the next claim.
- A worker whose lease has expired cannot complete or fail the task.
- Queued or leased tasks can be cancelled; cancellation revokes the active lease.
- A worker checks its lease after inference and before writing output, discarding
  output if the task was cancelled or its lease expired.
- Runtime task policy rejects protected operations and unsupported worker
  permissions before model inference; policy-denied tasks are terminal failures.
- Existing queue databases are migrated to support the cancelled terminal state.
- Retry attempts are bounded by the caller's maximum-attempt setting.
- The Ollama HTTP client validates response JSON shape and text content, and turns malformed or empty responses and request timeouts into explicit worker errors that follow the normal bounded retry path.
- Queue state survives process restarts when the same database file is reused.
- Append-only events record enqueue, lease, renewal, expiry, retry, failure,
  cancellation, and completion transitions.
- Event history is available through `LocalTaskQueue.list_events()`.
- Task status, result, and error are available through `LocalTaskQueue.get_task()`.

## Worker permission boundary

The worker is intentionally limited to validated artifact writing. Task payloads
cannot grant it shell, network, GitHub-write, or secret-reading permissions.
Protected operations are denied by the worker even if a task includes a
self-declared approval field. This does not provide identity-backed approvals;
local MCP access must remain restricted to trusted users.

## Important deployment boundary

The default database is `orchestration/local_tasks.sqlite3`. A database on a
GitHub-hosted runner is ephemeral unless explicitly persisted. The current
GitHub Actions workflows do not provide a continuously running coordinator,
shared multi-run database, or permanent worker service. The MCP bridge is local
stdio only and does not make the queue remotely accessible.

No paid database, hosted model API, or paid service is required for local use.
GitHub-hosted runner minutes and free model inference capacity remain finite.

## Remaining production work

1. Choose and verify a $0-compatible persistence and worker-hosting design, or
   explicitly accept bounded GitHub Actions runs and their finite quotas.
2. Add cross-process integration tests for restart, lease expiry, and contention.
3. Add network authentication only if a remote MCP deployment is explicitly designed.
4. Add operational monitoring for queue age, retries, worker health, and dead letters.

## Operational health check

Use `python -m scripts.health_check --db orchestration/local_tasks.sqlite3` to inspect queue health without exposing task content. The JSON report includes task counts, SQLite integrity, expired lease count, oldest queued age, and audit-event count. It reports `degraded` for integrity failures, expired leases, failed tasks, or a queue item older than the configured threshold (default: one hour). Exit codes are 0 = healthy, 1 = degraded, and 2 = check error. This is a queue/database check, not proof that Ollama or a remote service is reachable.
