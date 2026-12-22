# Jarvis Game Factory — Production Architecture

## Product contract

Jarvis Game Factory accepts a natural-language game brief and produces an editable Unreal Engine 5 project. The browser Game Studio is a prompt-entry, preview, and project-management surface; it is not the production game runtime.

The production pipeline is:

1. **Understand** — turn the brief into a versioned, validated design specification.
2. **Plan** — create a dependency-aware build plan for mechanics, world regions, entities, missions, assets, audio, and tests.
3. **Create assets** — generate or assemble Blender scenes, meshes, materials, rigs, and animations from explicit asset recipes; export validated FBX and a versioned manifest.
4. **Construct** — import assets into Unreal and build the project-specific world, actors, components, levels, missions, and simulation using reusable low-level systems.
5. **Verify** — compile, run deterministic simulations, test gameplay contracts, check navigation/reachability/softlocks, and profile performance.
6. **Repair** — diagnose failures, apply bounded targeted repairs, and rerun affected tests.
7. **Deliver** — save the editable Unreal project, generation spec, asset sources, validation evidence, and a packaged build when the target platform's toolchain is available.

No stage may claim success based only on a plan or generated source text. Each stage records artifacts and evidence.

## Non-negotiable architecture rules

- The prompt is the creative brief. No user-facing genre/template selector is required.
- Do not replace the current small template set with a larger preset catalog.
- Finished-game templates are not the generator. Reusable engine primitives, components, data schemas, and capability implementations are allowed.
- The planner composes systems based on the requested mechanics and their dependencies. It must not silently route to a generic collect-and-exit loop.
- A requested feature is either implemented and verified, partially supported with an explicit boundary, or reported unsupported. Never label a design description as an implemented mechanic.
- Generation is deterministic for a fixed prompt, spec version, seed, capability registry, and toolchain version.
- Keep the default workflow local and free. No paid APIs, hosted inference, Cloudflare, auto-billing, or required paid asset services.
- Treat generated content, imported files, and model output as untrusted input. Validate schemas, paths, sizes, names, and references before use.
- Preserve source assets and editable project files. The packaged build is an output, not the only deliverable.

## System architecture

### A. Prompt and design layer

Replace keyword-only inference as the authoritative designer with a staged design process:

- Brief normalization and extraction of explicit requirements, constraints, references, and unknowns.
- Structured design synthesis for player fantasy, world rules, camera, controls, mechanics, entities, interactions, missions, progression, economy, simulation, art, audio, accessibility, and target platform.
- Requirement traceability: every requested feature receives a stable requirement ID and maps to one or more planned systems, assets, tests, or an explicit unsupported reason.
- Contradiction and dependency analysis. Ask for clarification only when an ambiguity blocks safe or coherent construction; otherwise choose and record a reversible default.
- Versioned schema migration and validation. Preserve the original prompt and deterministic seed.

The specification must describe what the game is, not executable C++ or arbitrary Blueprint code. Runtime capabilities consume validated data through safe typed interfaces.

### B. Capability registry and planner

Each runtime capability is registered with:

- Stable capability ID and schema version.
- Supported inputs and output contracts.
- Required dependencies and incompatible combinations.
- Unreal implementation/component class.
- Required Blender or other asset types, if any.
- Supported platforms and known limits.
- Deterministic test fixtures and verification commands.
- Runtime cost estimate and performance budget.
- Status: implemented, partial, experimental, or unsupported.

The planner resolves a dependency graph, checks capability coverage, schedules asset and scene work, and emits a build plan. Adding a mechanic means implementing and testing a capability, not adding a genre branch.

### C. Blender asset production

Blender is the editable source-art pipeline, not merely an FBX conversion step.

- Build assets from prompt-derived asset briefs and reusable low-level modeling/geometry-node/material/rigging tools.
- Support meshes, collections, materials, armatures, animation actions, LODs, collision proxies, and export metadata.
- Keep generated .blend sources alongside deterministic export outputs.
- Export named collections to FBX with stable naming and object transforms.
- Manifest records schema version, source file, collection, object names/types/dimensions, material names, armature/rig information, animation actions and export settings, file sizes, and hashes.
- Unreal importer validates the manifest and confines every referenced file to the approved export root; reject traversal, symlinks escaping the root, malformed metadata, missing files, and oversized assets.
- Import into a controlled generated-asset namespace and write a second manifest mapping source IDs to Unreal asset paths.
- Asset generation must report whether an asset was procedurally built, assembled from an existing local library, or left as a placeholder. Do not claim custom modeling when only a primitive was emitted.

Character production requires a defined skeleton contract, retargeting rules, animation naming conventions, root-motion policy, and validation of required animation states. Automatic rigging/animation is a staged capability and must not be assumed available just because FBX export works.

### D. Unreal construction runtime

Unreal Engine 5 is the authoritative 3D runtime and project target.

Build modular, data-driven runtime systems from small reusable components. Initial system families should include:

- World/region layout, streaming boundaries, environment dressing, and lighting profiles.
- Player pawn/controller, camera modes, input mapping, movement, and interaction.
- Entity definitions, spawn rules, ownership, persistence, and save/load.
- Interaction targets, usable objects, doors, switches, terminals, and contextual actions.
- Navigation, collision, traversal validation, and spatial queries.
- Mission/objective graphs, prerequisites, completion conditions, rewards, and checkpoints.
- NPC schedules, perception, navigation, goals, needs, relationships, dialogue hooks, and state transitions.
- Vehicle/traffic, farming/resource production, puzzle state, stealth awareness, survival pressure, or other mechanics only through individually implemented capabilities.
- UI/HUD, audio events, settings, accessibility, and feedback.

The planner maps spec records to registered components and data assets. It may assemble a game-specific level graph, but it must not execute arbitrary generated code. Unknown capability IDs fail closed and appear in the generation report.

### E. Mission and progression construction

Represent missions as validated graphs rather than hard-coded scripts:

- Nodes declare objective type, parameters, completion conditions, failure conditions, and output events.
- Edges declare prerequisites and branching conditions.
- Validate that every required mission has a reachable start and terminal outcome.
- Detect unreachable objectives, cycles without exit conditions, missing references, and progression softlocks.
- Keep mission state serializable and testable.
- NPC dialogue and branching choices must map to explicit state transitions; decorative text alone is not a functioning quest.

### F. NPC and world simulation

NPCs are composed from reusable behavior capabilities and data:

- Schedules and daily activity windows.
- Navigation destinations and interaction affordances.
- Perception and response rules.
- Needs/goals and priority arbitration.
- Relationship/faction state where requested.
- Event-driven reactions and persistent state.
- LOD/simulation tiers: full behavior near the player, reduced updates at distance, and deterministic coarse simulation for unloaded regions.

Simulation must be bounded and profiled. NPC count, update frequency, navigation cost, and memory budget are explicit configuration limits. A crowd of moving placeholders is not a functioning social simulation.

### G. Verification, repair, and packaging

Every generated project receives a machine-readable report with requirement coverage and test evidence.

Required gates:

1. Schema validation and requirement-to-capability traceability.
2. Asset manifest validation, path confinement, import result validation, and missing-reference checks.
3. Unreal project generation and C++ compilation.
4. Editor startup and map-load smoke test.
5. Gameplay tests for controls, interactions, mission state transitions, save/load, and required mechanics.
6. Navigation/collision/reachability checks and mission softlock detection.
7. Deterministic seed/spec regression checks.
8. NPC simulation tests: schedule transitions, navigation outcomes, perception events, and state persistence.
9. Packaged build launch and core-loop completion on each declared target platform.
10. Performance profiling in representative worst-case scenes.

Repairs are limited, targeted, and repeatable. Each repair records the failing test, changed artifacts, and rerun results. Stop after a configured attempt limit and report unresolved failures rather than looping indefinitely.

Packaging is permitted only after all release-blocking gates pass. If the environment lacks Unreal's platform toolchain, preserve the complete editable project and mark packaging as blocked—not complete.

## Performance contract

The requested target is 60 FPS minimum in the defined acceptance suite. That is a measured release gate, not a guarantee across unknown hardware.

- Budget no more than 16.67 ms per frame.
- Record minimum FPS, 1% low, frame-time percentiles, CPU/GPU time, memory, resolution, graphics settings, scene, duration, and hardware.
- Test dense NPC scenes, traffic, interiors, effects, world streaming, and simultaneous systems.
- Use distance-based simulation, instancing, LODs, async loading, pooled actors, spatial partitioning, and profiling-guided optimization.
- Do not reduce visual quality silently to meet the target; report the trade-off and settings.
- Declare supported hardware tiers. A machine without a suitable discrete GPU may not meet UE5's visual and 60 FPS target simultaneously; this must be measured rather than promised.

## Delivery layout

Each generated game should be saved as a self-contained project folder with:

- GameSpec.json and the original brief.
- BuildPlan.json and capability/requirement coverage report.
- Assets/Blender/ source .blend files and export manifests.
- Assets/Unreal/ imported asset references and mapping manifest.
- Unreal project source, configuration, content, and tests.
- Reports/ compile, validation, simulation, packaging, and performance evidence.
- A packaged build when successfully produced.

The user must be able to open and edit the Unreal project without Jarvis running. Reopening the project must not require a paid hosted service.

## Delivery milestones and exit criteria

### M0 — Honest foundation

- Keep existing GameSpec and Blender/Unreal handoff stable.
- Document legacy browser builders as preview-only and prevent them from being described as the production generator.
- Establish schema/versioning, capability registry contract, build-plan contract, and report format.

### M1 — First end-to-end generated Unreal vertical slice

- Prompt generates a complete spec and dependency plan.
- Blender creates or assembles a small coherent asset set and exports a validated manifest.
- Unreal imports assets and constructs a small playable level from data.
- Player can move, interact with at least one prompt-specific system, complete a mission, and save/load.
- Automated editor/gameplay smoke tests pass.
- Editable project is delivered; package only if the target toolchain is present.

### M2 — Composable gameplay systems

- Add separately tested capabilities for mission graphs, NPC schedules/perception, inventory/resources, interaction, and world events.
- Multiple unrelated prompts produce different mechanics and scene structures without genre-template routing.
- Unsupported systems remain explicit.

### M3 — Rich world and asset generation

- Expand Blender modeling, materials, rigging, animation, environment assembly, and asset validation.
- Expand Unreal world construction, streaming, interiors, and NPC simulation.
- Prove each new system with automated tests and a representative playable prompt.

### M4 — Production quality and packaging

- Full regression, repair loop, editor automation, packaged-build tests, performance profiling, and human playtests.
- All requested release-blocking requirements implemented or explicitly negotiated as unsupported.
- 60 FPS gate passes on the declared supported hardware configurations.
- Clean checkout can regenerate, open, build, and play the project.

## Current baseline — do not overstate

At the time this architecture was written:

- Browser Game Studio still uses legacy 2D world builders internally.
- GameSpec is an early prompt-derived data foundation, not a complete game design planner.
- Unreal has a starter project and a subsystem that loads/validates JSON; it does not yet construct arbitrary scenes or mechanics from that data.
- Blender can export collections to FBX and record metadata; actual automatic custom modeling, complete rig/animation generation, and real application-level export verification remain future work.
- Unreal Editor compilation, real Blender-to-Unreal import, gameplay automation, packaging, and measured 60 FPS are not yet verified.

These are explicit engineering gaps, not completed capabilities.
