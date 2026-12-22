# Jarvis UE5 production project

**Engine target:** Unreal Engine 5.9  
**Project:** `EpicGame.uproject`  
**Project type:** C++ desktop game runtime  
**3D authoring:** Blender 4.5 LTS → FBX

This is the production-engine foundation for prompt-generated games. The existing first-person starter is still a scaffold; the new integration makes Unreal able to consume Jarvis's versioned game-design artifact.

## Included foundation

- UE 5.9 project descriptor and game/editor C++ targets.
- C++ first-person character with capsule collision and an eye-height camera.
- WASD movement, mouse-look, and Space jump.
- A lightweight runtime test floor, landmarks, and E-key interaction objective.
- `UJarvisGameSpecSubsystem`, a Blueprint-accessible GameInstance subsystem that loads and validates the prompt-derived JSON artifact.
- A local Blender-to-Unreal FBX export workflow and asset manifest.

## Controls

| Input | Action |
|---|---|
| W / A / S / D | Move |
| Mouse | Look |
| Space | Jump |
| E | Interact with the test console |

## Prompt-to-runtime data handoff

Jarvis's Game Studio produces a versioned `GameSpec.json`. Copy the exported file into:

```text
game/Unreal/Saved/Jarvis/GameSpec.json
```

At runtime, call `GetGameInstanceSubsystem<UJarvisGameSpecSubsystem>()` and then `LoadGameSpec()`. The subsystem:

- accepts only a filename within `Saved/Jarvis` (no absolute paths or traversal);
- rejects empty files and files larger than 2 MiB;
- validates schema version 1, a non-empty source prompt, a design object, and well-formed system IDs;
- exposes `HasRequestedSystem`, `GetRequestedSystems`, and the original JSON to Blueprint/C++.

This is a safe data bridge, not an arbitrary code execution system. It does not yet construct every scene, gameplay system, or objective from the JSON. Those runtime builders are the next implementation stage.

## Prompt-derived Unreal construction (Step 2)

Game Studio's **Export Detailed GameSpec + Build Plan** downloads a JSON envelope containing `gameSpec` (schema v2) and `buildPlan`. Copy that file to:

```text
game/Unreal/Saved/Jarvis/GameSpec.json
```

When the project starts, `AEpicGameMode` asks `UJarvisGameSpecSubsystem` to load and validate the file. The loader accepts the legacy v1 GameSpec or the v2 export envelope, still rejects unsafe filenames, malformed JSON, unsupported versions, empty prompts, malformed systems/entities, and files larger than 2 MiB.

If a valid spec is present, `AJarvisGeneratedWorldActor` constructs a collision-enabled greybox directly from the spec:
- Creates one 120 m × 120 m spatial region per prompt-derived region (bounded to 16), with deterministic placement, floor, perimeter walls, and landmarks.
- Creates visual entity markers from requested entity records (bounded to 128).
- Spawns E-key interactable objective actors from objective descriptions (bounded to 64); objectives must be completed in order.
- Persists objective progress to `Saved/Jarvis/Progress.json`, matched against the exact source prompt, seed, and objective count; malformed or mismatched saves are ignored. Completed objectives are restored on startup, and only remaining objective actors are spawned.
- Uses engine-provided cube geometry and instanced meshes, so no downloaded or paid assets are required.
- Logs generated region/entity/objective counts. If loading or construction fails, the game falls back to the safe starter environment.

This is a real data-to-level construction path, but it is deliberately a **greybox vertical slice**. Entity markers are not yet fully modeled/animated characters, buildings are not enterable interiors, objective actors currently execute a simple sequential objective chain, not arbitrary mission graph branching, and the builder does not claim to implement unsupported mechanics such as traffic, farming, stealth AI, or a full NPC simulation. Blender-generated assets are not automatically produced in this step.

## Blender asset workflow

See [the Blender pipeline guide](../Blender/README.md). In short:

1. Create reusable models, materials, rigs, and animations in Blender.
2. Organize exportable assets into named collections.
3. Export each collection as FBX and generate `jarvis-assets.json`.
4. Copy the Blender export folder to `Saved/Jarvis/BlenderExport`.
5. Enable the Unreal **Python Editor Script Plugin** and run `Content/Python/import_jarvis_assets.py`.
6. Review imported assets and the generated `Saved/Jarvis/ImportedAssets.json` manifest before referencing them in generated scenes and actors.

No cloud asset service, paid plugin, or external Python package is required.

## Open and build

1. Install Unreal Engine **5.9** and the platform's C++ toolchain.
2. Open `EpicGame.uproject` in Unreal Editor.
3. Allow Unreal to generate project files and compile the `EpicGame` module.
4. Launch the project.

Do not change the pinned engine version without updating the descriptor and rerunning validation.

## Verification checklist

These checks require Unreal Editor on a supported machine:

- [ ] Unreal regenerates project files and compiles the C++ module without errors.
- [ ] The project launches without a startup crash.
- [ ] WASD movement, continuous mouse look, jumping, and landing work.
- [ ] The E-key test interaction activates only when the console is targeted.
- [ ] A valid GameSpec loads and exposes its requested systems.
- [ ] Invalid JSON, unsupported schema versions, path traversal, and oversized files are rejected.
- [ ] Blender exports a real test scene and the FBX files import correctly through the Unreal Editor importer.
- [ ] The Unreal importer rejects malformed manifests, unsafe paths, and missing FBX files.
- [ ] No repeating errors appear in the Output Log.
- [ ] A packaged build launches independently of the editor.

Record OS, CPU, GPU, resolution, settings, build configuration, and measured frame times before making any 60 FPS claim.

## Verification status

Python CI can check source structure and the data-contract guardrails. It cannot compile Unreal C++, launch Unreal Editor, run Blender's exporter, import FBX assets, or verify packaged gameplay. Those application-level checks remain open until performed on a machine with Unreal Engine 5.9 and Blender installed.

## Next runtime milestones

1. Turn each registered design system into a tested Unreal runtime component.
2. Construct prompt-derived entities, scenes, rules, and objectives from the spec.
3. Import the Blender manifest into a controlled Unreal asset registry.
4. Add in-engine functional tests, deterministic generation checks, and packaged-build tests.
5. Profile the actual target hardware before optimizing quality/performance trade-offs.
