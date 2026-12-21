# Jarvis Orchestration

## Implemented components

- `local_queue.py`: SQLite task queue with atomic claims, leases, renewal,
  retries, deduplication, ownership checks, and JSON results.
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

The current queue supports `queued`, `leased`, `completed`, and `failed`.
A lease has one owner and expires unless renewed. Retries are bounded. The broader
lifecycle in `orchestration/config.json` is a target workflow specification; it is
not fully enforced by the SQLite queue today.

## Trust boundaries

- Model output is parsed and validated before artifact persistence.
- The model does not receive shell or repository access from the worker.
- Generated files are written beneath a constrained workspace.
- The worker does not execute generated code.
- Treat task payloads and generated output as untrusted data.
- Never place credentials in prompts, task records, logs, or generated files.

## Not yet production-complete

- The SQLite database is single-host state; GitHub-hosted runner disks are ephemeral.
- There is no always-on cloud coordinator or distributed worker pool.
- The MCP bridge is not present in the repository's default branch at this revision.
- Approval requirements in `config.json` are declarative and are not yet a complete
  runtime policy-enforcement layer.
- Queue cancellation, audit-event history, dead-letter inspection, and service-level
  monitoring still need implementation and integration tests.

Jarvis is not considered complete until the operational gaps above are either
implemented and verified or explicitly resolved by an accepted deployment design.
