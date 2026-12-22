# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist agent roles, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Honest status:** The repository contains a UE 5.9 C++ starter and a new Blender-to-Unreal production pipeline. The pipeline code is committed, but a local Blender export, Unreal import, editor compile, playable build, gameplay test, and performance result are only complete after they are run on a machine with those tools installed.

## Production game toolchain

**Unreal Engine 5.9 is the production runtime. Blender is the 3D asset authoring tool.** The browser Game Studio remains a separate fast 2D prototyping surface.

The connected pipeline is documented in [game/Unreal/PIPELINE.md](game/Unreal/PIPELINE.md). From the repository root:

```bash
python scripts/game_pipeline.py doctor
python scripts/game_pipeline.py generate-assets
python scripts/game_pipeline.py import-assets
python scripts/game_pipeline.py build
```

It creates an editable Blender city asset pack, exports FBX, imports the static meshes into UE, and compiles the UE editor target. Blender and UE 5.9 must be installed locally; set `BLENDER_EXECUTABLE` and `UE_ROOT` (or `UNREAL_EDITOR_CMD`) when they are not on PATH. The Unreal Python Editor Script Plugin is required for the import step. No paid service or cloud build is introduced.

A successful code review or offline test is not a substitute for running these commands. Do not claim UE compilation, a playable build, a human playtest, or 60 FPS until evidence from an actual target machine is recorded.

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Repository map

- `GAME_FACTORY_PLAN.md` — competition and delivery process.
- `ENGINE_DECISION.md` — production engine and acceptance boundaries.
- `game/Unreal/` — UE 5.9 C++ production project and Blender import pipeline.
- `scripts/game_pipeline.py` — local UE5/Blender pipeline driver.
- `scripts/blender/` — Blender asset-generation scripts.
- `game/contenders/` — independent prototypes and review artifacts.
- `orchestration/` — local task queue, worker, and MCP bridge.
- `scripts/validate_project.py` — offline repository validation.
- `tests/` — automated regression checks.

## Free-first operating boundary

Jarvis's orchestration remains free-first. UE5 and Blender can be used locally without adding paid model APIs, paid hosting, paid asset subscriptions, or cloud build machines. The actual machine must have enough storage, memory, and GPU capability for the chosen project and assets.

## Verification

```bash
python scripts/validate_project.py
python -m unittest discover -s tests -v
python scripts/game_pipeline.py doctor
```

The automated repository checks validate code and structure. The pipeline commands are the local engine integration gates. Actual Editor launch, packaging, human playtesting, and hardware profiling remain explicit acceptance steps.
