# Jarvis V1 — Acceptance Evidence

**Release:** Jarvis V1 — The First Awakening  
**Evidence date:** 2026-12-20  
**Repository commit tested by CI:** `f4b16e01627d82d17a4f61ceef28e809ad41a16e`

## Real local-model acceptance

The user ran `python3 -m scripts.v1_acceptance` from the updated Chromebook Linux checkout. The command returned a successful JSON report.

| Field | Observed result |
|---|---|
| Status | `passed` |
| Model | `qwen2.5-coder:1.5b` |
| Worker backend | `OllamaBackend` |
| MCP transport | `stdio` |
| Task ID | `f2b445e8ed1848369780c97fe38d0dc3` |
| Elapsed time | 59.1 seconds |
| Artifact | `qa/V1_SMOKE_TEST.md` |
| Artifact size | 2,463 bytes |

Verified stages:

1. A real local Ollama model responded.
2. MCP stdio initialized, discovered tools, and submitted the task.
3. The worker completed the task and saved the required artifact.
4. MCP stdio retrieved the completed result.

The acceptance command uses a temporary database and workspace. The artifact is therefore evidence of the run, not a persistent deliverable in the user's project workspace.

## Continuous integration

Both workflows passed on the tested main commit:

- [Validate project foundation, run 241](https://github.com/320TonyStark/Jarvis/actions/runs/50734476425)
- [Python tests, run 232](https://github.com/320TonyStark/Jarvis/actions/runs/50734476398)

The Python test workflow covers the queue, worker, context handling, MCP server, and acceptance harness with automated tests and test doubles where appropriate. CI does not replace the real local-model run above.

## What this evidence does not establish

- No Unreal Engine Editor build or playable game was produced or tested.
- No game simulation, human playtest, or 60 FPS performance benchmark was run.
- No multi-studio production-pipeline acceptance was performed.
- No clean-machine installation transcript or hardware benchmark was captured.
- No security certification or zero-defect guarantee is implied.

## Release interpretation

This evidence supports the V1 local task-workshop promise. It does not certify the broader Jarvis autonomous game factory vision.
