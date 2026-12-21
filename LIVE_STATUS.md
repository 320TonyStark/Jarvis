# Jarvis — Live Project Status

**Priority:** Finish Jarvis infrastructure. Game creation and game-contender automation remain paused.

## Implemented on main

- SQLite queue with leases, bounded retries, deduplication, cancellation, audit history, and task lookup.
- Local Ollama worker with structured response validation and bounded artifact persistence.
- 10 studios and 500 registered role definitions.
- Specialist scheduling, studio-lead synthesis, peer-review scheduling, revision scripts, and workforce snapshots.
- Local stdio MCP bridge.
- Default-deny worker capability policy.
- Queue health checks and worker timeout/restart recovery tests.
- GitHub Actions validation and Python tests.

## Current development branch

Branch `build-secure-cloud-control-plane` adds an optional authenticated HTTP control API:

- Bearer-token authentication (minimum 32 characters).
- Task submission with idempotency keys.
- Bounded task listing and status/result retrieval.
- Task cancellation and payload-free health snapshots.
- 40 KiB request cap, 100-task list cap, loopback-only default bind.
- Tests for authentication, privacy, bounds, idempotency, and cancellation.

Documentation: [REMOTE_CONTROL_API.md](orchestration/REMOTE_CONTROL_API.md).

This is a single-host API, not a deployed cloud control plane. It does not create
distributed persistence, a remote worker, or always-on inference. For remote
access it must sit behind TLS termination and a firewall; do not expose its
plain-HTTP server directly to the public internet.

## Remaining milestones

1. Merge the authenticated API only after all CI checks pass and review is complete.
2. Build a unified production runner that coordinates studio work, lead synthesis,
   cross-studio review, evidence-based revisions, and QA acceptance gates.
3. Add repeatable end-to-end orchestration tests with deterministic fake models.
4. Run a real local Ollama trial and record measured outcomes, failures, retries,
   artifacts, and QA results. Fake-backend CI is not a substitute.
5. Decide whether the single-host $0 model is acceptable or whether a separately
   approved provider and deployment design are needed.

## Cost and hosting boundary

No paid API, paid hosting, cloud database, or always-on deployment is configured.
GitHub-hosted runners are temporary and have finite quotas. The current HTTP API
is code only and has not been deployed. No cloud operation or billing change is
authorized.

## Completion standard

Jarvis is not complete until its control interface, studio coordination,
quality gates, persistence, security controls, recovery, and actual end-to-end
runtime have been tested and their limits accepted. No overall completion
percentage is claimed.
