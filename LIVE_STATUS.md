# Jarvis — Live Project Status

**Priority:** Finish Jarvis infrastructure. Game creation and game-contender automation remain paused.

## Implemented on main

- SQLite queue with leases, bounded retries, deduplication, cancellation, audit history, and task lookup.
- Local Ollama worker with structured response validation and bounded artifact persistence.
- 10 studios and 500 registered role definitions.
- Specialist scheduling, studio-lead synthesis, peer-review scheduling, revision scripts, and workforce snapshots.
- Local stdio MCP bridge, default-deny worker policy, health checks, and timeout/restart recovery tests.
- GitHub Actions validation and Python test matrix.

## Current development: PR #49

[Add authenticated single-host remote control API](https://github.com/320TonyStark/Jarvis/pull/49)

This branch now contains:

- A bearer-authenticated HTTP API for task submission, idempotency, bounded listing, status/result retrieval, cancellation, and health snapshots.
- Loopback-only default binding, 32+ character token requirement, 40 KiB request cap, and payload-free task status responses.
- A unified production runner connecting all ten studio workforces, cross-studio reviews, evidence-based revision, QA gates, and provisional judging.
- An incremental JSON report recording stage order, durations, pass/fail outcomes, and honest evidence limits.
- Tests for API security/behavior and pipeline stage ordering/failure stops.

## How to run the production pipeline

After all ten contender packages pass static validation and Ollama, Node, and Chromium dependencies are ready:

```bash
python -m scripts.run_production_pipeline \
  --db artifacts/production-run-001.sqlite3 \
  --workspace game/contenders \
  --model qwen2.5-coder:7b
```

Use a new, empty database for each run. Full instructions: [PRODUCTION_PIPELINE.md](PRODUCTION_PIPELINE.md).

## Remaining work

1. Review PR #49 and confirm all latest GitHub Actions checks pass before merging.
2. Run the pipeline end to end with the real local Ollama model and available browser test environment.
3. Record actual task counts, model failures/retries, stage durations, artifact validation, browser results, simulation results, and any blocked studios.
4. Decide whether the single-host $0 model is acceptable or whether a separately approved cloud provider is required.

## Important boundaries

The API is a single-host control interface, not distributed cloud persistence.
Its built-in HTTP server must not be exposed directly to the public internet;
remote access requires TLS termination and a firewall. No cloud provider has
been provisioned, no deployment has occurred, and no paid service or billing
change is authorized.

The production pipeline uses local Ollama and runs sequentially. AI peer review
is not human playtesting. Automated browser/input tests do not certify target
hardware performance or prove long-session stability.

## Completion standard

Jarvis is not complete until the control interface, coordinated studio
production, QA/revision gates, recovery behavior, and real-model end-to-end
trial have passed and the $0 hosting limitations are accepted.
