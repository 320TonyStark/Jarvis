# Game Project Integration

Jarvis has two deliberately separate game paths:

- **Browser Game Studio:** the mobile-first procedural 2D prototype surface. It is useful for fast mechanic experiments, but it is not the production 3D engine.
- **Production game:** the Unreal Engine 5.9 C++ project in [Unreal](Unreal/README.md). This is the authoritative production runtime target.

## UE5 + Blender are now connected in the production workflow

Jarvis now includes an executable local pipeline for generating Blender assets, importing them into Unreal, and compiling the UE editor target:

- [UE5 + Blender pipeline guide](Unreal/PIPELINE.md)
- `scripts/game_pipeline.py` — readiness, Blender generation, Unreal import, and C++ build driver.
- `scripts/blender/generate_city_assets.py` — deterministic modular low-rise, mid-rise, and corner-building asset generator.
- `game/Unreal/Scripts/import_blender_assets.py` — Unreal Editor Python FBX importer.

The asset pipeline is real integration code, not an assertion that this environment has the user's local Blender or Unreal installation. Install Blender and UE 5.9 locally, then run:

```bash
python scripts/game_pipeline.py doctor
python scripts/game_pipeline.py generate-assets
python scripts/game_pipeline.py import-assets
python scripts/game_pipeline.py build
```

The project descriptor enables Unreal's Python Script Plugin and Editor Scripting Utilities; accept any first-open activation/restart prompt. The driver fails with a useful error when a required tool is missing; it never downloads software, changes the pinned engine version, or pretends a build passed.

## Production verification gates

The following remain separate, required gates:

1. Blender must actually create the editable `.blend`, FBX, and manifest.
2. Unreal must import and save the generated static meshes.
3. The UE 5.9 editor target must compile.
4. The project must launch and pass its player, camera, collision, and interaction checklist.
5. A packaged build and human playtest must be recorded.
6. Performance must be profiled on declared reference hardware. No 60 FPS claim is valid without measured minimum FPS and 1% lows.

The `contenders/` directory remains a separate idea/prototype workspace; generated browser artifacts are not automatically production-ready UE assets.
