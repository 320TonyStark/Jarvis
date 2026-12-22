# Jarvis Blender → Unreal asset pipeline

**Target runtime:** Unreal Engine 5.9  
**Authoring tool:** Blender 4.5 LTS (FBX export)

Jarvis now has two Blender paths: deterministic procedural blockout generation from a GameSpec, and export of authored or generated collections as Unreal-ready FBX files. Procedural output is editable Blender geometry intended as a useful first asset pass—not finished art, rigged animation, or a substitute for human/AI-assisted detailed modeling.

## Generate an editable asset scene from a GameSpec

Export the detailed GameSpec + Build Plan from Game Studio. Run:

\`\`\`bash
blender --background --python game/Blender/scripts/generate_from_gamespec.py -- --spec GameSpec.json --output-dir Generated
\`\`\`

The script:
- Accepts GameSpec v1, v2, or the detailed \`{ gameSpec, buildPlan }\` envelope.
- Validates the prompt, schema version, entity array, seed, and 2 MiB input bound.
- Uses the GameSpec seed for repeatable placement and variation.
- Creates editable collections for detected entity kinds, including buildings/rooms, vehicles, citizens/creatures, trees, crops, roads, doors, and objective markers.
- Stores the source prompt, seed, and generated collection manifest as scene metadata.
- Writes a \`.blend\` source file without network access or third-party Python packages.

The generator is deliberately bounded to 24 entity kinds and 12 repeated instances per kind. It uses procedural meshes and simple materials; it does not claim to generate production-quality character anatomy, UVs, detailed textures, skeletal rigs, or animation. Unsupported entity kinds receive a clearly generic blockout rather than silently disappearing.

## Export to FBX

Run the exporter against the generated scene:

\`\`\`bash
blender --background Generated/Jarvis_Generated_<seed>.blend --python game/Blender/scripts/export_assets.py -- --output-dir Generated/FBX
\`\`\`

Optional flags:
- \`--collection CollectionName\`: export one exact collection name.
- \`--scale 1.0\`: FBX unit scale multiplier (default 1.0).
- \`--no-animation\`: disable animation baking.
- \`--output-dir PATH\`: required destination directory.

Each exportable collection becomes one FBX. \`jarvis-assets.json\` records relative file names, object names, dimensions, material slots, and the source blend file. Collection and object ordering is stable for unchanged input.

## Import into Unreal

1. Open \`game/Unreal/EpicGame.uproject\` in Unreal Engine 5.9.
2. Copy the FBX files and \`jarvis-assets.json\` into \`game/Unreal/Saved/Jarvis/BlenderExport\`.
3. Enable Unreal's **Python Editor Script Plugin**.
4. Run \`Content/Python/import_jarvis_assets.py\` from Unreal Editor.
5. Review \`Saved/Jarvis/ImportedAssets.json\` and the imported objects in \`/Game/JarvisGenerated\`.

The importer validates the manifest, confines source file paths to the export folder, checks each FBX exists, and records the imported Unreal object paths. It does not yet bind imported objects automatically to the C++ world builder; that runtime asset-registry integration remains a separate milestone.

## Authoring conventions

- Use one collection per reusable prop, modular building, character, or environment kit.
- Apply object transforms before export; use metres in Blender where practical and verify Unreal's centimetre scale on import.
- Keep object and material names stable and descriptive.
- Separate collision meshes with a \`UCX_\` prefix where custom FBX collision is needed.
- Keep source \`.blend\` files alongside the project source art and export FBX files to a generated-content staging folder.
- Replace procedural blockouts with authored production assets as the art pipeline matures.

## Safety, reproducibility, and verification

- Both scripts run inside Blender's bundled Python API; no pip packages, network access, hosted inference, or paid assets are required.
- The scripts operate on local files and do not execute arbitrary scripts embedded in asset files or upload assets.
- The same GameSpec and seed produce the same logical layout; FBX binary bytes may vary across Blender versions.
- Python source-level checks do not prove Blender API compatibility. A real Blender background generation/export and Unreal Editor import must be run on a machine with Blender 4.5 and Unreal 5.9 installed.
- The generated geometry is a procedural greybox asset kit, not a finished arbitrary-game art generator.
