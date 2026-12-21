# Jarvis Orchestration

## Implemented components

- `local_queue.py`: SQLite task queue with atomic claims, leases, renewal,
  retries, deduplication, ownership checks, task cancellation, append-only
  lifecycle events, and task lookup.
- `mcp_server.py`: dependency-free MCP stdio server exposing `submit_task`,
  `list_tasks`, and `get_task` against the same SQLite queue.
- `ai_worker.py`: bounded worker process using local Ollama inference by default;
  validates model output and persists approved artifact packages.
- `swarm_coordinator.py`: seeds independent studio task packets from the role registry.
- `agent_workforce.py`: schedules specialist contributions, lead synthesis,
  peer-review tasks, and workforce activity snapshots.
- `scripts/run_studio_team.py` and `scripts/run_peer_reviews.py`: execute
  bounded workforce and review cycles.
- GitHub Actions: bounded automation and CI workflows.

The 500 registry entries are role definitions, not 500 running processes.
Current model-backed tasks execute sequentially in the configured workflow.

## Task lifecycle

The SQLite queue supports `queued`, `leased`, `completed`, `failed`, and
`cancelled`. A lease has one owner and expires unless renewed. Retries are
bounded. Lifecycle events are retained in the append-only `task_events` table.
The broader lifecycle in `orchestration/config.json` remains a target workflow
specification and is not fully enforced by the SQLite queue.

## MCP bridge

See [MCP_SERVER.md](MCP_SERVER.md) for setup. The bridge is a local stdio
integration only; it does not provide remote network access or cloud persistence.
The MCP process and worker must use the same database path.

## Trust boundaries

- Model output is parsed and validated before artifact persistence.
- The model does not receive shell or repository access from the worker.
- The worker does not execute generated code.
- Runtime policy defaults to artifact writing only; protected operations and
  unapproved capabilities are rejected before model inference.
- The MCP bridge only submits and reads queue records; it cannot execute commands.
- Treat task payloads and generated output as untrusted data.
- Never place credentials in prompts, task records, logs, or generated files.

## Not yet production-complete

- The SQLite database is single-host state; GitHub-hosted runner disks are ephemeral.
- There is no always-on cloud coordinator or distributed worker pool.
- The local stdio MCP bridge has no network authentication or remote transport.
- The worker enforces a narrow default-deny capability policy, but there is no
  identity-backed human approval service or remote authorization layer.
- Cross-process restart recovery is covered by automated tests; real local Ollama
  inference still requires the opt-in smoke test on a machine running Ollama.
- A $0 cloud architecture decision is documented in `CLOUD_ARCHITECTURE.md`;
  no always-on cloud deployment is claimed.

Jarvis is not considered complete until the operational gaps above are either
implemented and verified or explicitly resolved by an accepted deployment design.

## Queue health check

Run a read-only operational check against the same SQLite database used by the MCP server and worker:

```bash
python -m scripts.health_check --db orchestration/local_tasks.sqlite3
```

The command prints JSON and exits with code 0 when healthy, 1 when attention is needed, or 2 when the check cannot run. It checks SQLite integrity, expired leases, terminal failures, and the age of the oldest queued task. Set `--max-queue-age-seconds` to change the queue-age threshold. The report intentionally excludes task titles, payloads, results, and error text.
