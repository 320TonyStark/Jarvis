# Jarvis V1 — The First Awakening

<small>Release notes draft. This document does not represent a published or tagged release.</small>

## What V1 is

Jarvis V1 is a local-first AI task workshop. It gives a configured local Ollama model a bounded task through a persistent SQLite queue, validates the structured artifact package, saves the output, and exposes task submission and retrieval through a local MCP stdio server.

## Included

- Persistent SQLite task queue with task lifecycle state, leases, bounded retries, deduplication, cancellation, and event history.
- Local Ollama-backed model worker.
- Bounded, explicit project context with path and sensitive-file protections.
- Structured artifact parsing, validation, and safe workspace persistence.
- Local MCP stdio tools for task submission, listing, and retrieval.
- Queue health diagnostics and a readiness checker.
- One-command real-model acceptance workflow: `python -m scripts.v1_acceptance`.
- Automated offline test suite and Python 3.10–3.12 CI coverage.
- Installation, first-task, troubleshooting boundaries, and release-scope documentation.

## Known limitations

- A real local Ollama acceptance run must pass before the V1 tag is published.
- Local model quality, speed, and memory use depend on the selected model and host hardware.
- The worker processes one task at a time per worker process.
- The 500 registered identities are specialist role definitions, not 500 active AI agents.
- The ten-studio production pipeline is experimental and not a turnkey V1 user workflow.
- Generated code is not automatically executed, built, or playtested.
- No finished Unreal Engine game, 60 FPS guarantee, human playtest, or deployment result is included.
- The MCP server is local stdio only; it is not a public network service.
- GitHub-hosted CI uses test doubles for model-dependent tests and does not replace the real-model acceptance run.

## Before publishing the V1 tag

1. Run `python -m orchestration.doctor` on the release machine.
2. Run `python -m scripts.v1_acceptance` and retain its JSON report.
3. Run `python scripts/validate_project.py`.
4. Run `python -m unittest discover -s tests -v`.
5. Review the known limitations and record the exact OS, hardware, model, and results.
6. Only then create the V1 release tag and publish these notes.

## Project direction

V1 is the first milestone, not the final vision. Future versions can add stronger project understanding, dependable planning and delegation, bounded collaboration, artifact integration, richer QA, and a verified game-production pipeline. Each capability must be supported by reproducible evidence.
