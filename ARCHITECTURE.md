# Jarvis Architecture

## Implemented runtime baseline

- **Role registry:** 500 registered role definitions across 10 studios. These are
  identities/configurations, not 500 active processes.
- **Task queue:** SQLite-backed queue with atomic claims, leases, renewal,
  retries, deduplication, and task results.
- **Model worker:** bounded Python worker that calls local Ollama inference,
  validates structured output, and writes files inside a constrained workspace.
- **Workforce scheduler:** separate specialist contribution tasks, lead synthesis,
  peer-review scheduling, and activity snapshots.
- **Repository and CI:** GitHub is the source of truth for code and review; GitHub
  Actions provides bounded, event-triggered automation and test runners.

## Current task lifecycle

The executable queue currently supports:

`queued → leased → completed`

or

`queued → leased → queued/failed`

Leases are renewed by active workers. Expired leases are reclaimable, and expired
workers cannot settle tasks. The broader lifecycle in `orchestration/config.json`
is a design target and is not fully enforced by the queue.

## Trust boundaries

- Task content, repository files, generated output, and external data are untrusted.
- The model receives task text, not unrestricted shell or repository access.
- Worker output is validated before persistence.
- Generated code is not executed by the worker.
- Workspace path checks prevent writes outside the assigned team folder.
- Secrets must never be passed through prompts or stored in task artifacts.

## Deployment and completion boundaries

The current implementation is a useful local/bounded-run foundation, not a
production always-on cloud service. GitHub-hosted runners are temporary, and
SQLite files on those runners do not provide shared persistence across runs.
No paid hosting or paid inference provider is configured.

The repository's configured approval gates are not yet a complete runtime
permission system. The MCP bridge is not present in the default branch at this
revision. These must be integrated and tested before Jarvis can be called
operationally complete.

## Completion gates

1. Durable task state across worker/coordinator restarts and the chosen deployment.
2. Verified MCP task submission, status, and result retrieval with access controls.
3. Bounded workers with lease recovery, cancellation, retries, and audit history.
4. Runtime-enforced permissions, safe workspace isolation, and secret handling.
5. Monitoring, health checks, actionable failure reports, and recovery procedures.
6. Repeatable integration tests against the actual deployed runtime.
7. A verified $0 deployment design with explicit free-tier limits and no auto-billing.
