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
- GitHub Actions validation and Python tests.
- Jarvis-only structural validator.

## MCP bridge

The user's local stdio bridge exposes `submit_task`, `list_tasks`, and `get_task` over the shared SQLite queue. The queue now has the `get_task()` method required for result retrieval. The MCP server file and its tests are not yet on the GitHub default branch, so the bridge has not been integrated or verified here. A local stdio server is not automatically connected to this ChatGPT session.

## Not yet complete

- Merge and verify the local MCP bridge implementation.
- End-to-end task submission, worker execution, and result retrieval.
- Durable shared task state across cloud workflow runs.
- Always-on coordinator/worker hosting under the $0 constraint.
- Runtime permission and approval enforcement.
- Dead-letter handling, monitoring, and health checks.
- Integration and restart-recovery tests against the real runtime.
- Clean-install setup verification.

## Automation state

The previous game-generation workflow has been changed to manual-only. It no longer starts from normal pushes. The replacement workflow validates Jarvis infrastructure only.

## Cost and hosting boundary

No paid API or paid hosting has been intentionally configured. GitHub-hosted runners are temporary and have finite free quotas. A passing CI run is not proof of a permanently running cloud service.

## Completion standard

Jarvis is not complete until its MCP interface, worker lifecycle, persistence, security controls, monitoring, recovery, and $0 deployment model have been tested end to end. No overall completion percentage is claimed.
