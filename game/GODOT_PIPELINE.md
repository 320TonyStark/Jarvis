# Jarvis Godot Game Factory

Godot 4.8 is the sole game engine supported by Jarvis. Blender is used for
asset authoring, with binary glTF (.glb) as the interchange format.

## Current playable city slice

The project now includes:
- First-person WASD movement, mouse-look, jump, sprint, and E interaction.
- A deterministic multi-block city with roads, sidewalks, facade detail, and
  actual doorway openings.
- Lightweight loop-based traffic and pedestrian actors.
- Enterable starter interiors with solid walls/floors and an exit interaction.
- A persistent cash counter and a repeatable office-shift job reward.
- A compact HUD with controls, money, and feedback messages.

This is a playable vertical slice, not a claim that every planned open-world
system is complete. There is not yet a full vehicle-driving system, complex
traffic rules, advanced pedestrian navigation, a large hand-authored world,
save/load, audio, mission progression, or polished art/animation.

## Hardware profile

The project defaults to Godot's Compatibility renderer (OpenGL 3.3) to support
modest hardware. Use authored meshes, materials, composition, static/baked
lighting where appropriate, and scalable simulation detail. Compatibility
mode does not guarantee a particular frame rate.

Godot 4.8 standard (GDScript) is the supported editor line. Blender is the
optional asset-authoring tool. The Blender-to-engine interchange format is
binary glTF (.glb), imported by Godot's native resource pipeline.

## Controls

- W/A/S/D: move.
- Mouse: look; left click recaptures the mouse after Esc.
- Shift: sprint.
- Space: jump.
- E: enter a building, use a work station, enter a car, or exit a vehicle/interior.
- In a car, W/S accelerate or reverse, A/D steer, Space brakes, and E exits.
- Esc: release the mouse.

## Setup and commands

Install Godot 4.8 and Blender. Set `GODOT_EXECUTABLE` and
`BLENDER_EXECUTABLE` if they are not on PATH.

    python scripts/game_pipeline.py doctor
    python scripts/game_pipeline.py generate-assets
    python scripts/game_pipeline.py import-assets
    python scripts/game_pipeline.py validate
    python scripts/game_pipeline.py run
    python scripts/game_pipeline.py inspect

Build exports require an explicitly configured export preset:

    python scripts/game_pipeline.py build --preset Linux

The pipeline uses fixed commands and bounded timeouts. MCP callers cannot pass
arbitrary shell commands, filesystem paths, or export destinations.

## Performance acceptance

A headless smoke test only checks that the scene starts and does not report
script/resource errors. It is not a frame-rate test. 60 FPS must be measured on
the target device using the real city, camera, graphics settings, and simulation
load. No universal FPS guarantee is made.

## Layout

- `project.godot`: Godot project configuration and autoloads.
- `scenes/main.tscn`: first-person city scene.
- `scenes/interior_room.tscn`: enterable starter interior.
- `scenes/city_hud.tscn`: cash and interaction HUD.
- `scripts/player_controller.gd`: first-person controller.
- `scripts/city_world.gd`: procedural blocks, roads, sidewalks, traffic, and pedestrians.
- `scripts/game_state.gd`: money and job state.
- `scripts/interior_room.gd`: enter/exit and room construction.
- `scripts/blender/generate_godot_assets.py`: Blender city asset generator.

## Safe AI implementation workflow

To ask the local Ollama model to implement a focused change in an existing Godot script, use the contract-driven implementation runner:

    python -m scripts.run_godot_implementation --objective "Improve first-person movement responsiveness without breaking existing controls" --paths scripts/player_controller.gd --contract /path/to/feature-contract.json

The runner accepts only explicitly allowlisted files under `game/Godot/scripts/` (up to four per run). An independent JSON acceptance contract is mandatory. It names required functions/tokens, forbidden tokens, and an existing project-local GDScript behavior test that is not part of the generated file set. Jarvis checks the contract before staging, runs Godot editor import and scene startup in Bubblewrap, executes the independent behavior test in that same sandbox, and publishes only if all gates pass. If a source file changes while generation is running, publication is refused rather than overwriting the concurrent edit. A validation failure leaves the working project unchanged.

Set `OLLAMA_HOST`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT`, and optionally `OLLAMA_NUM_PREDICT` to configure the local generation request. The runner does not grant the model shell, Git, network, or arbitrary filesystem access. Static contract checks and an independent behavior script improve correctness coverage, but they do not replace visual review, human playtesting, or target-device performance testing. See [Feature verification contracts](../docs/FEATURE_VERIFICATION.md) for the schema and authoring rules.
