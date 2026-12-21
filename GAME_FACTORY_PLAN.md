# Game Factory Competition and Delivery Plan

## Purpose

Turn the 500 registered specialist identities into a measurable game-design and development competition, then use evidence from the strongest prototypes to build one cohesive, polished game.

This document is an execution plan. It does not claim that 500 agents are running, that prototypes exist, or that simulations have already been performed.

## Non-negotiable operating rules

- Preserve the user's hybrid execution preference: local workers for private/local development and cloud workers for suitable independent research or design tasks.
- Use the local MCP task bridge when it is actually connected to the ChatGPT client. Until then, use the repository's available GitHub workflow and clearly report the boundary.
- Start with a bounded worker pool. The 500 registry entries are role identities, not 500 active model processes.
- Every generated artifact is a proposal until independently reviewed and tested.
- Do not claim a build, simulation, playtest, benchmark, or passing test without recorded evidence.
- Keep the default branch usable. Use isolated branches/worktrees and explicit file ownership.
- Never give workers unrestricted access to secrets, destructive commands, deployment, or untrusted host systems.

## Competition structure

### Stage A — Independent game proposals

All 500 registered identities receive a bounded proposal task appropriate to their specialization. Each proposal must define:

1. A distinct game premise and player fantasy.
2. The core gameplay loop and a 10-minute play session.
3. World structure, player controls, camera, and interaction model.
4. Visual direction and a feasible asset pipeline.
5. NPC/AI, progression, economy, audio, and accessibility needs.
6. Technical risks, engine requirements, and target hardware assumptions.
7. A vertical-slice plan, measurable acceptance criteria, and test strategy.

Proposals must be meaningfully distinct; near-duplicates are clustered rather than counted as separate innovations.

### Stage B — Cross-specialist teams

Cluster the strongest proposals into candidate teams. Each candidate must have coverage for direction, engineering, worldbuilding, art, gameplay, AI, audio, economy, QA, and performance. Assign one accountable lead and explicit file/interface ownership.

Use a small number of active teams per wave. Queue the rest rather than starting hundreds of simultaneous model calls.

### Stage C — Prototype competition

Each candidate team builds the smallest playable vertical slice that demonstrates its central idea. A prototype must include:

- A repeatable launch/build procedure.
- A controllable player and reliable camera.
- One representative environment.
- One complete gameplay loop with clear feedback.
- Representative interaction or NPC behavior where central to the concept.
- Basic settings and accessibility considerations.
- Automated checks plus a documented manual playtest.

A concept-only document is not a playable prototype and must not be scored as one.

### Stage D — Simulation, testing, and independent critique

For every prototype, record:

- Build and launch result.
- Automated test results and known coverage gaps.
- Reproducible manual playtest observations.
- Crash, freeze, input, collision, navigation, and progression defects.
- Performance captures with hardware, resolution, graphics settings, scene, duration, minimum FPS, 1% low, frame-time percentiles, CPU/GPU time, and memory.
- Independent reviews from teams that did not implement the prototype.

Simulation results must distinguish automated model simulations from actual engine execution and human playtests.

### Stage E — Compare, combine, and improve

Score candidates using the same rubric:

| Dimension | Weight |
|---|---:|
| Core gameplay quality and clarity | 20 |
| Playability and control reliability | 15 |
| World and systems cohesion | 15 |
| Visual quality and art direction | 15 |
| Technical architecture and stability | 10 |
| NPC/world simulation quality | 10 |
| Performance and scalability | 10 |
| Accessibility and usability | 5 |
| **Total** | **100** |

Scores require written evidence. A high score cannot compensate for a broken build or missing core loop. The review board selects the strongest foundations, identifies compatible innovations, and records conflicts before combining them. Do not blindly merge incompatible systems or art directions.

### Stage F — Production game

Create one integrated production roadmap from approved evidence. Implement in vertical slices, with continuous integration and independent QA. Expand the world only after the core loop is stable and enjoyable.

## Performance and quality gates

The user's hard target is **at least 60 FPS at all times during the defined acceptance and stress-test suite** on the declared minimum reference hardware and supported graphics settings.

- Frame-time budget: at most 16.67 ms per frame.
- The measured minimum FPS and 1% low must both remain at or above 60 throughout the acceptance suite; averages alone do not pass.
- Any repeatable dip below 60 FPS in a required test scene is a performance failure to investigate and fix before acceptance.
- Capture representative worst-case scenes, including dense NPCs, traffic, interiors, effects, and streaming.
- Track CPU, GPU, memory, loading, and stutter separately.
- Optimize from profiling evidence; preserve visual quality where possible.
- Publish the exact hardware, resolution, graphics settings, test duration, and scene set with every result. A 60 FPS claim is not valid without these details.
- No finite benchmark can guarantee performance on every unknown computer. Supported hardware must be declared; every supported configuration must pass the same 60 FPS gate.
- P0/P1 stability defects block feature expansion and release.

## Required task packet

Every worker task must include:

- Task ID, assigned role, and objective.
- Context and relevant source files.
- Exact permitted paths and tools.
- Explicit non-goals.
- Dependencies and interface contracts.
- Acceptance criteria and verification commands.
- Expected artifacts and evidence.
- Risk level, time/token budget, and retry policy.

Every result must include status, summary, changed paths (if any), tests actually run, evidence, limitations, and proposed follow-up tasks. Text-only worker output must never be represented as a repository modification.

## Engine decision: Unreal Engine 5

**Production target selected: Unreal Engine 5 (UE5).** Jarvis should use UE5 for the eventual integrated production game, including its 3D world, player controller, vehicles, NPCs, interiors, lighting, animation, audio, and gameplay systems. This is an engine-direction decision, not evidence that a UE5 project or playable UE5 game already exists.

- Keep the current HTML/JavaScript contenders as independent idea prototypes and research artifacts. Do not present them as UE5 builds or assume they can be copied directly into UE5.
- The next engine-specific milestone is a minimal UE5 vertical slice with a clean project, launch/build instructions, one controllable player, a stable camera, one small environment, and one complete interaction/gameplay loop.
- Choose and record an exact UE5 release when the project is created. Do not silently upgrade the engine version during a production milestone.
- Use Unreal's standard C++ and Blueprint workflows where appropriate; keep gameplay systems modular and testable.
- Keep the existing free-first Jarvis orchestration. UE5 is free to begin developing with, but engine compilation, editor automation, asset storage, and hosted build capacity can exceed free GitHub runner limits. Do not add paid hosting, paid compute, or paid services. Prefer local UE5 development/build verification on a suitable machine, with cloud CI limited to lightweight checks unless a genuinely free compatible runner is verified.
- Do not claim a UE5 build, editor test, packaged game, or 60 FPS result until it has actually been run and recorded on declared hardware.

## Current blockers and next decisions

1. **Engine version and project bootstrap:** UE5 is selected; the exact version and actual project source are still pending.
2. **Target hardware/platform:** must be declared before performance results can be meaningful.
3. **Runnable worker execution:** the bounded local Ollama worker, specialist teams, peer reviews, review-driven revisions, browser input simulations, and provisional scorecards are wired into the workflow. These are separate queued tasks handled sequentially by the same local model, not 500 parallel model instances.
4. **MCP availability:** the local stdio bridge is a separate local integration and is not automatically connected to this ChatGPT session.
5. **Game source:** no playable game project is currently integrated under `game/`.

Do not fabricate these decisions. Resolve engine and reference hardware before building engine-specific project files or claiming a 60 FPS result.

## Immediate execution sequence

1. Validate the repository, worker, task queue, and MCP bridge independently.
2. Add lease renewal, cancellation, structured task validation, and audit events to the queue.
3. Add a sandboxed worker adapter with explicit read/write path allowlists and bounded command execution.
4. Establish a small end-to-end team that can create a branch, implement a tiny change, run tests, and return evidence for review.
5. Complete the ten first-round submissions, backfill specialist teams where early submissions predate team activation, then run peer reviews, review-driven revisions, browser input simulations, and provisional AI judging.
6. Human-review the scorecards and confirm the UE5 production scope and reference hardware.
7. Create the UE5 project using a pinned engine version and build the first production vertical slice.
8. Build, manually playtest, and benchmark the vertical slice on declared hardware.

## Definition of done

The factory is operational only when a real task can be submitted, leased, executed in an isolated worker, produce reviewable artifacts, pass independent verification, and be traced through an audit record. The game is playable only when a clean checkout can build and launch it and a tester can complete its core loop.
