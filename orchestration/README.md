# Jarvis Orchestration

## Implemented components

- `local_queue.py`: SQLite task queue with atomic claims, leases, renewal,
  retries, deduplication, ownership checks, task cancellation, append-only
  lifecycle events, and task lookup.
- `mcp_server.py`: dependency-free MCP stdio server exposing queue operations,
  a shared agent workspace board, isolated Git worktree creation, scoped file
  reads/writes, diff review, and assignment validation for connected AI clients.
- `remote_api.py`: optional bearer-authenticated HTTP control API for one
  trusted host; see [REMOTE_CONTROL_API.md](REMOTE_CONTROL_API.md).
- `ai_worker.py`: bounded worker process using local Ollama inference by default
  or an explicitly selected Anthropic Claude API provider; validates model output
  and persists approved artifact packages.
- `swarm_coordinator.py` and `agent_workforce.py`: studio scheduling,
  specialist contributions, lead synthesis, peer-review tasks, and activity snapshots.
- `scripts/run_production_pipeline.py`: fail-fast coordinator connecting all
  ten studio workforces, cross-studio reviews, evidence-based revisions, QA
  gates, and provisional judging. See [PRODUCTION_PIPELINE.md](../PRODUCTION_PIPELINE.md).
- GitHub Actions: bounded automation and CI workflows.

The 500 registry entries are role definitions, not 500 running processes.
Each studio cycle activates four specialist tasks and one lead task, sequentially.

## Task lifecycle

The SQLite queue supports `queued`, `leased`, `completed`, `failed`, and
`cancelled`. A lease has one owner and expires unless renewed. Retries are
bounded. Lifecycle events are retained in the append-only `task_events` table.
The broader lifecycle in `orchestration/config.json` remains a target workflow
specification and is not fully enforced by the SQLite queue.

## MCP and HTTP control interfaces

See [MCP_SERVER.md](MCP_SERVER.md) for the local stdio bridge. It is not a
network service.

See [REMOTE_CONTROL_API.md](REMOTE_CONTROL_API.md) for the optional HTTP API.
It supports authenticated submission, bounded listing, status/result retrieval,
cancellation, and health snapshots. It binds to loopback by default and must
sit behind TLS and a firewall for remote use. Both interfaces and the worker
must share the same database file.

## Runtime diagnostic intake

The authenticated Jarvis Desktop API exposes `POST /v1/diagnostics`. It
accepts a small allowlisted browser/runtime report and queues two independent
reviews: an engineering runtime diagnosis and a QA regression-test plan.
Identical reports are deduplicated. URL query strings/fragments are stripped,
unknown fields are rejected, and report sizes are bounded.

Example request body:

```json
{
  "source": "webllm",
  "message": "Object has already been disposed",
  "stack": "Error: disposed",
  "model": "Qwen2.5-0.5B-Instruct-q4f16_1-MLC",
  "url": "https://jarvis.example/"
}
```

The local Desktop-served PWA now captures browser errors and rejected
promises, plus errors caught during model initialization/generation. It shows
a diagnostic consent panel and sends nothing automatically. The send control
is enabled only when the app is served from a loopback hostname, the same-origin
/app-config endpoint supplies the in-memory bearer token, and a diagnostic
is available. The browser sends to the same-origin /v1/diagnostics endpoint;
it does not make cross-origin requests to localhost from GitHub Pages.

This endpoint requires the local Desktop bearer token. The local Ollama worker
must be running to process queued reviews. Agents receive a bounded context
allowlist and artifact-write-only permissions; they cannot execute code or
apply fixes. Their reports are proposals until a separate test run verifies
them.

## Coordinated studio and QA pipeline

Run `python -m scripts.run_production_pipeline --db <fresh-db.sqlite3>`
after all ten contender packages pass static validation. The runner executes
each studio's four specialists and lead, ten cross-studio reviews, evidence-
based revision, and automated package/syntax/Chromium/input-simulation checks.
It stops on the first failed or timed-out stage and writes a measured JSON report.
A fresh SQLite database is required for each run. The full procedure and limits
are in [PRODUCTION_PIPELINE.md](../PRODUCTION_PIPELINE.md).

Automated checks do not constitute human playtesting or certify target-hardware
performance. The pipeline uses local Ollama and is not a cloud daemon.

## Trust boundaries

- Model output is parsed and validated before artifact persistence.
- The model does not receive shell or repository access from the worker.
- The worker does not execute generated code.
- Runtime policy defaults to artifact writing only; protected operations and
  unapproved capabilities are rejected before model inference.
- The MCP bridge exposes queue records and bounded file operations inside
  explicitly assigned Git worktrees; it does not expose a shell, execute generated
  code, push branches, or merge into the default branch.
- The HTTP API requires a bearer token, caps request bodies and list sizes, and
  omits submitted payloads from task status responses.
- Treat task payloads and generated output as untrusted data.
- Never place credentials in prompts, task records, logs, or generated files.

## Not yet production-complete

- The SQLite database is single-host state; GitHub-hosted runner disks are ephemeral.
- There is no always-on cloud coordinator or distributed worker pool.
- The HTTP API is not deployed; its built-in server is plain HTTP and requires
  a TLS-terminating reverse proxy and firewall before remote exposure.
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


See [MULTI_AI_COORDINATION.md](MULTI_AI_COORDINATION.md) for the multi-agent isolation protocol, shared assignment workflow, and Claude connection options.


See [MCP_SERVER.md](MCP_SERVER.md) for connecting multiple local MCP clients to the same queue and scoped workspaces. See [MULTI_AI_COORDINATION.md](MULTI_AI_COORDINATION.md) for branch isolation, review, and integration gates.
