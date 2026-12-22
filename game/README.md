# Game Project Integration

Jarvis's production 3D game target is **Godot 4.8 only**. Unreal Engine is not
part of the game-factory toolchain, project templates, validation, or MCP tools.

## Production game
- [Godot game factory pipeline](GODOT_PIPELINE.md)
- `game/Godot/project.godot` — authoritative project.
- `game/Godot/scenes/main.tscn` — first-person 3D city scene.
- `game/Godot/scenes/interior_room.tscn` — enterable starter interior.
- `game/Godot/scenes/city_hud.tscn` — cash and interaction HUD.
- `game/Godot/scripts/` — player, city, pedestrian, traffic, interior, and economy systems.
- `scripts/game_pipeline.py` — Godot doctor, Blender asset generation, GLB
  import, validation, runtime smoke test, inspection, and export.
- `scripts/blender/generate_godot_assets.py` — deterministic Blender city
  kit generator exporting binary glTF for Godot.

## Workflow
Install Godot 4.8 standard and Blender, then run:

```sh
python scripts/game_pipeline.py doctor
python scripts/game_pipeline.py generate-assets
python scripts/game_pipeline.py import-assets
python scripts/game_pipeline.py validate
python scripts/game_pipeline.py run
python scripts/game_pipeline.py inspect
```

The project uses the Compatibility renderer for modest hardware. It is a
starting foundation, not a claim that the full city simulation or 60 FPS target
has already been achieved. Real performance must be measured on the target PC.
