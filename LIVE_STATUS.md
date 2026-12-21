# Jarvis — Live Project Status

**Priority:** Finish Jarvis's own infrastructure. Game generation is paused.

## Implemented

- SQLite queue with atomic claims, expiring leases, renewal, bounded retries, and deduplication.
- Append-only task lifecycle audit history.
- Explicit cancellation for queued and leased tasks, including lease revocation.
- A post-inference lease check that discards generated output if the task was cancelled.
- Migration of older SQLite queue databases to support cancellation.
- Direct task lookup for status, result, and error retrieval.
- Local Ollama-backed worker with structured-output validation.
- 10 studios and 500 registered role definitions.
- Specialist task orchestration, lead synthesis, peer-review scheduling, and workforce snapshots.
- Dependency-free local MCP stdio bridge with `submit_task`, `list_tasks`, and `get_task`.
- MCP tests, including a fake-worker end-to-end queue-to-artifact test.
- GitHub Actions validation, Python tests, and Jarvis-only structural validation.

## MCP bridge

PR [#42](https://github.com/320TonyStark/Jarvis/pull/42) is merged to `main` as `f94d3aad61ae99e1cb9003859f2b97c0d7335677`. Start it with:

```bash
python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3
```

The MCP process and a separately running worker must use the same database path. It exposes queue submission and retrieval only; it does not execute commands or provide GitHub access. The test suite includes a fake-worker integration test that submits through MCP, processes a task, and retrieves its result and artifact.

This is a local stdio integration only. It does not provide remote network access, cloud persistence, an always-on worker, or an automatic connection to this ChatGPT session. The PR's Python 3.10, 3.11, and 3.12 tests plus project validation passed before merge; post-merge checks were queued at the time of this update.

## Not yet complete

- Verify the real local Ollama worker and clean-install instructions end to end.
- Durable shared task state across cloud workflow runs and restart recovery.
- Always-on coordinator/worker hosting under the $0 constraint.
- Runtime permission and approval enforcement.
- Dead-letter handling, monitoring, and health checks.
- Integration tests against the actual runtime and interruption recovery.
- Authenticated remote MCP, if a remote deployment is selected.

## Automation state

The previous game-generation workflow has been changed to manual-only. It no longer starts from normal pushes. The replacement workflow validates Jarvis infrastructure only.

## Cost and hosting boundary

No paid API or paid hosting has been intentionally configured. GitHub-hosted runners are temporary and have finite free quotas. A passing CI run is not proof of a permanently running cloud service. The Cloudflare check on PR #42 reported a failed build with deployment state "Not deployed"; deployment status after merge still needs independent verification.

## Completion standard

Jarvis is not complete until its MCP interface, worker lifecycle, persistence, security controls, monitoring, recovery, and $0 deployment model have been tested end to end. No overall completion percentage is claimed.
