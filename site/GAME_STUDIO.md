# Jarvis Game Studio

## Product direction

The browser forge is a lightweight prompt and preview surface. The production 3D path is Unreal Engine 5.9, with Blender 4.5 LTS as the 3D asset-authoring and export tool. A game prompt is the creative brief; users should not choose from a fixed genre/template menu.

## Current browser prototype limitations

The browser runtime is still a limited 2D prototype with legacy Explorer, Platformer, and Arena world builders. Removing the visible mode selector and adding a design specification did not remove those internal templates. It does not yet generate arbitrary 3D games, custom 3D assets, or complete gameplay systems. Unsupported mechanics must remain visible as unsupported rather than being disguised as a close-enough template.

## Production pipeline

1. **Prompt → design:** Jarvis converts the prompt into a versioned GameSpec describing world, camera, requested systems, entities, interactions, rules, objectives, progression, art/audio direction, and level structure.
2. **Design → runtime:** Unreal Engine 5.9 is the game runtime. The C++ `UJarvisGameSpecSubsystem` loads the bounded JSON artifact from `Saved/Jarvis/GameSpec.json`, validates its schema, and exposes requested systems to C++ and Blueprint. This is the data handoff foundation; it is not yet a universal scene/gameplay generator.
3. **Design → assets:** Blender 4.5 LTS is the 3D authoring pipeline. Named Blender collections export to FBX with a JSON asset manifest. Reviewed assets are imported into Unreal and used by generated scenes.
4. **Build → validate:** Generated projects must pass schema checks, deterministic tests, collision/reachability checks where applicable, Unreal compile/runtime checks, packaged-build checks, and human playtests.

## Blender export

```bash
blender --background scene.blend --python game/Blender/scripts/export_assets.py -- --output-dir game/Unreal/Content/JarvisGenerated/Incoming
```

The exporter uses Blender's bundled Python API and does not require network access or third-party Python packages. See [Blender pipeline](../game/Blender/README.md).

## Unreal project

Open [EpicGame.uproject](../game/Unreal/EpicGame.uproject) with Unreal Engine 5.9. See [UE5 runtime setup](../game/Unreal/README.md).

## Cost and execution boundaries

- Local/free-first; no paid APIs, hosted inference, Cloudflare, or billable cloud dependency.
- Blender and Unreal run on the user's own supported machine.
- Jarvis imports design data and reviewed assets; it does not execute generated native code or arbitrary scripts from imported assets.

## Acceptance gates

No general-purpose generation, polished gameplay, editor compile, packaged build, or 60 FPS claim is complete until the corresponding engine/device tests and human playtests have been performed and recorded.
