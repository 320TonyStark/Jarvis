# Production Engine Decision

## Decision

**Selected engine: Unreal Engine 5 (UE5).**

UE5 is the production target for Jarvis's eventual integrated game. It is a suitable foundation for an ambitious 3D game with a large explorable world, vehicles, pedestrians and NPCs, enterable buildings, interiors, lighting, animation, audio, and interconnected gameplay systems.

## What this decision does—and does not—mean

- It establishes the target engine for production.
- It does not mean a UE5 project has already been created.
- It does not mean any existing HTML/JavaScript contender is already a UE5 game.
- It does not prove that the game builds, runs, or meets the 60 FPS target.
- It does not lock an exact UE5 point release; that must be recorded when the project is bootstrapped.

## Staged implementation

1. **Project bootstrap:** create a clean UE5 project, pin the engine version, record platform and build steps, and verify a clean launch.
2. **Playable foundation:** add a controllable player, reliable first-person camera, input settings, collision, and one small test environment.
3. **Core loop:** implement one complete activity with clear feedback and repeatable tests.
4. **World systems:** add modular environment streaming, enterable interiors, vehicles, traffic, pedestrians, and NPC systems in measured increments.
5. **Quality and performance:** profile representative worst-case scenes and optimize from evidence. The 60 FPS requirement is a release gate on declared reference hardware, not an assumed property of choosing UE5.

## Free-first operating boundary

Jarvis's existing orchestration remains free-first. UE5 is available to start developing without an upfront engine purchase, but that does not make every build environment or asset free. Do not introduce paid APIs, paid hosting, paid build machines, paid asset subscriptions, or auto-billing.

The current GitHub-hosted workflow is designed around lightweight repository and browser-prototype checks. It must not be treated as a UE5 build runner. Unreal editor and packaged-build verification should initially run on a suitable development machine; only add cloud engine builds if a compatible no-cost runner is actually available and its limits are understood.

## Acceptance evidence

Before calling the UE5 foundation operational, record:
- Exact UE5 version and project template.
- Supported operating system and target platform.
- Clean project build and launch result.
- Player movement, camera, and input test results.
- Reproducible test scene and core-loop result.
- Hardware, resolution, quality settings, test duration, minimum FPS, and 1% low for performance claims.

No result should be marked passed without evidence from an actual run.
