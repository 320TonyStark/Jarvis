# Jarvis Blender → Unreal asset pipeline

**Target runtime:** Unreal Engine 5.9  
**Authoring tool:** Blender 4.5 LTS (FBX export)

Blender is the 3D authoring stage for Jarvis-generated games. Jarvis can prepare an asset brief from the game specification; a creator can then model, UV, texture, rig, and animate in Blender. This exporter packages authored collections as Unreal-friendly FBX files and writes a deterministic JSON manifest beside them.

## Export

Run the script from Blender's UI (Scripting workspace) or Blender's background process:

```bash
blender --background your_scene.blend --python game/Blender/scripts/export_assets.py -- --output-dir game/Unreal/Content/JarvisGenerated/Incoming
```

Optional flags:

- `--collection CollectionName`: export one named collection.
- `--scale 1.0`: FBX unit scale multiplier (default 1.0).
- `--no-animation`: disable animation baking.
- `--output-dir PATH`: required destination directory.

Each exported collection becomes one FBX. A scene-level fallback collection is used when mesh objects are not assigned to a collection. `jarvis-assets.json` records relative file paths, object names, dimensions, material slots, and the source blend file. Export order and manifest ordering are stable.

## Import into Unreal

1. Open `game/Unreal/EpicGame.uproject` in Unreal Engine 5.9.
2. Import the FBX files from `Content/JarvisGenerated/Incoming` using the Content Browser.
3. Review scale, forward/up orientation, collision, material assignments, skeleton compatibility, and LODs before use.
4. Move approved assets into the generated game's content folder and reference them from the generated level/Blueprints.

The exporter deliberately does not auto-import or execute generated scripts in Unreal. Import remains an explicit editor operation so creators can inspect assets and settings.

## Asset conventions

- Use one collection per reusable prop, modular building, character, or environment kit.
- Apply object transforms before export; use metres in Blender where practical and verify Unreal's centimetre scale on import.
- Keep object and material names stable and descriptive.
- Separate collision meshes with a `UCX_` prefix where custom FBX collision is needed.
- Keep source `.blend` files in the project source-art folder; export FBX files to the generated-content staging folder.
- Use real mesh geometry and authored materials; do not rely on primitive placeholders for final art.

## Safety and reproducibility

- The exporter runs inside Blender and uses its bundled Python API; no pip packages or network access are required.
- It exports scene data only. It does not execute arbitrary scripts embedded in asset files, install add-ons, or upload assets.
- Output files are deterministic in naming and ordering for an unchanged scene. FBX binary bytes may still vary across Blender versions.
- Keep generated assets and source art in the local project; no hosted asset service is required.

## Current integration boundary

The exporter and manifest contract are implemented as a local pipeline. The UE runtime subsystem reads Jarvis's bounded, versioned `Saved/Jarvis/GameSpec.json` design artifact. Asset manifest import into Unreal's Asset Registry and automatic scene construction are subsequent integration steps. A successful Blender export, Unreal import, editor compile, and packaged runtime still require validation on a machine with those applications installed.
