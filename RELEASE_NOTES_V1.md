# Jarvis V1 — The First Awakening

<small>Release candidate notes. The real-model acceptance and automated CI gates have passed; the V1 version tag has not yet been published.</small>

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

## Verification evidence

The V1 real-model acceptance workflow passed on 2026-12-20 in the user's Chromebook Linux environment:

- **Status:** passed
- **Model:** `qwen2.5-coder:1.5b`
- **Backend:** `OllamaBackend`
- **Transport:** MCP stdio
- **Task ID:** `f2b445e8ed1848369780c97fe38d0dc3`
- **Elapsed time:** 59.1 seconds
- **Artifact:** `qa/V1_SMOKE_TEST.md` (2,463 bytes, created in the acceptance run's temporary workspace)
- **Verified path:** real Ollama response → MCP task submission → worker completion and artifact save → MCP retrieval of completed result.

GitHub Actions on commit `f4b16e01627d82d17a4f61ceef28e809ad41a16e` also passed:

- [Validate project foundation — run 241](https://github.com/320TonyStark/Jarvis/actions/runs/50734476425)
- [Python tests — run 232](https://github.com/320TonyStark/Jarvis/actions/runs/50734476398)

The acceptance script uses an isolated temporary database and workspace; its generated artifact is removed when the run exits. The evidence above records the observed result, not a retained production artifact.

## Known limitations

- This acceptance run verifies the local task workflow only; it is not a human playtest, game-engine build, performance benchmark, or deployment test.
- Local model quality, speed, and memory use depend on the selected model and host hardware.
- The worker processes one task at a time per worker process.
- The 500 registered identities are specialist role definitions, not 500 active AI agents.
- The ten-studio production pipeline is experimental and not a turnkey V1 user workflow.
- Generated code is not automatically executed, built, or playtested.
- No finished Unreal Engine game, 60 FPS guarantee, human playtest, or deployment result is included.
- The MCP server is local stdio only; it is not a public network service.
- GitHub-hosted CI uses test doubles for model-dependent tests and does not replace the real-model acceptance run.
- The acceptance run did not capture a hardware benchmark or a full clean-machine installation transcript.

## Release status

The real-model acceptance and the two required GitHub Actions workflows have passed. Queue lifecycle, recovery, cancellation, ownership, and concurrency behavior have automated regression coverage. Context-safety and MCP behavior also have automated tests.

The V1 release is ready for its final release-candidate review. Before publishing the version tag, confirm the setup instructions on a clean machine and review the exact release commit and known limitations. Do not interpret this release as the completion of the larger autonomous game-production vision.

## Project direction

V1 is the first milestone, not the final vision. Future versions can add stronger project understanding, dependable planning and delegation, bounded collaboration, artifact integration, richer QA, and a verified game-production pipeline. Each capability must be supported by reproducible evidence.
