# Jarvis UE5 + Blender production pipeline

This directory is the production 3D path. The browser Game Studio remains a fast 2D prototype surface; it is not a substitute for this pipeline.

## Toolchain

- **Unreal Engine 5.9** — gameplay runtime, C++ project, editor, packaging.
- **Blender** — procedural and authored 3D asset creation.
- **FBX** — interchange format for the starter asset pipeline.
- **Python** — deterministic orchestration and validation glue.

The host-platform resolver explicitly supports Windows (`Win64`), Linux (`Linux`), and macOS (`Mac`). It selects the matching Unreal Build Tool wrapper and editor command binary from `UE_ROOT`; unsupported hosts are reported instead of silently falling back to a different target.

No paid API, cloud build service, or auto-billing is introduced. Install Blender and UE 5.9 locally using their official installers. Set `BLENDER_EXECUTABLE` and `UE_ROOT` (or `UNREAL_EDITOR_CMD`) when executables are not on PATH. The same repository and commands are used on all three supported desktop operating systems.

## One-command readiness check

From the repository root:

```bash
python scripts/game_pipeline.py doctor
```

The report distinguishes detected tools from completed verification. A missing local installation is reported honestly; the script never silently downloads an engine or changes versions.

## Generate real Blender assets

```bash
python scripts/game_pipeline.py generate-assets
```

This launches Blender in background mode, creates a deterministic modular city asset pack (low-rise, mid-rise, and corner building exemplars), saves the editable `.blend`, exports FBX, and writes a JSON manifest under:

`game/Unreal/Artifacts/BlenderExports/`

The generated geometry is starter art for pipeline validation. It is not represented as a finished environment or a substitute for a human art pass.

## Import into Unreal

The project descriptor enables Unreal's **Python Script Plugin** and **Editor Scripting Utilities**. The readiness report checks that both are enabled before marking Unreal import ready. On first open, accept any plugin activation/restart prompt, then run:

```bash
python scripts/game_pipeline.py import-assets
```

The driver starts `UnrealEditor-Cmd` in unattended mode and executes `Scripts/import_blender_assets.py`. It captures the complete process log and requires the import script's `JARVIS_UNREAL_IMPORT_OK` marker; a zero exit code alone is not accepted as proof of import. Blender generation likewise requires its `JARVIS_BLENDER_EXPORT_OK` marker and both expected output files. The script imports the FBX as static meshes, preserves separate mesh objects, uses the Blender transform manifest to assemble them into a new editable `/Game/Generated/Maps/BlenderCity_Demo` level, adds a ground plane and PlayerStart, saves assets under `/Game/Generated/City`, and emits a machine-readable success line. The command is only considered successful when the Unreal process exits with code 0 and the import script reports imported assets in the log.

## Compile the UE editor target

Set `UE_ROOT` to the installed UE 5.9 root and run:

```bash
python scripts/game_pipeline.py build
```

This calls the platform Unreal Build Tool wrapper for the `EpicGameEditor` target (Windows, Linux, and macOS paths are resolved separately). A successful compile does not by itself prove the game launches or plays correctly.

## Verification ladder

1. `python scripts/game_pipeline.py doctor` — tool discovery and project structure.
2. `python scripts/game_pipeline.py generate-assets` — actual Blender background execution and FBX creation.
3. `python scripts/game_pipeline.py import-assets` — actual Unreal FBX import and package save.
4. `python scripts/game_pipeline.py build` — actual UE C++ editor-target compilation.
5. Open the project, run the map, and complete the player/camera/interaction checklist in this directory's parent README.
6. Profile representative worst-case scenes on declared reference hardware. Do not claim 60 FPS without measured minimum FPS and 1% low.

## Troubleshooting

- **Blender not found:** set `BLENDER_EXECUTABLE` to the executable path.
- **Unreal editor not found:** set `UNREAL_EDITOR_CMD`, or set `UE_ROOT` to the UE installation root.
- **Import says no assets:** confirm the Python Editor Script Plugin is enabled and inspect the Unreal log for FBX importer errors.
- **Build script not found:** check that `UE_ROOT` points to the actual engine root, not the project folder.
- **Wrong engine version:** the project is pinned to 5.9; do not silently build against a different release.

## Current evidence boundary

The pipeline code and automated tests can be reviewed in GitHub. This ChatGPT environment does not expose the user's installed Blender or UE Editor, so it cannot claim that a local Blender export, Unreal import, UE compile, packaged build, gameplay test, or 60 FPS benchmark has run. Run the commands above on the development machine to create those results.
