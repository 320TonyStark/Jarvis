#!/usr/bin/env python3
"""Import a Blender jarvis-assets.json manifest inside Unreal Editor's Python.

Copy the Blender export folder to Saved/Jarvis/BlenderExport, then run this
script from Unreal Editor's Python console or Execute Python Script command.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MANIFEST_RELATIVE = Path("Jarvis") / "BlenderExport" / "jarvis-assets.json"
OUTPUT_RELATIVE = Path("Jarvis") / "ImportedAssets.json"
DESTINATION = "/Game/JarvisGenerated"


def safe_asset_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", str(value)).strip("_")
    return cleaned[:80] or "Asset"


def import_manifest(unreal_api, manifest_path, output_path):
    manifest_path = Path(manifest_path).resolve()
    output_path = Path(output_path).resolve()
    if not manifest_path.is_file() or manifest_path.stat().st_size <= 0:
        raise ValueError("Blender asset manifest is missing or empty.")
    if manifest_path.stat().st_size > MAX_MANIFEST_BYTES:
        raise ValueError("Blender asset manifest exceeds the 2 MiB limit.")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schemaVersion") != 1 or manifest.get("exportFormat") != "fbx":
        raise ValueError("Unsupported Blender asset manifest schema or export format.")
    assets = manifest.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("Blender asset manifest contains no assets.")

    tasks = []
    expected = []
    for asset in assets:
        if not isinstance(asset, dict):
            raise ValueError("Malformed asset entry.")
        filename = asset.get("file")
        if not isinstance(filename, str) or Path(filename).name != filename or not filename.lower().endswith(".fbx"):
            raise ValueError("Asset entries must reference a local FBX filename only.")
        source_file = manifest_path.parent / filename
        if source_file.resolve().parent != manifest_path.parent:
            raise ValueError(f"Asset path escapes the Blender export folder: {filename}")
        if not source_file.is_file() or source_file.stat().st_size <= 0:
            raise ValueError(f"Referenced FBX file is missing or empty: {filename}")

        has_armature = bool(asset.get("hasArmature"))
        animation_baked = bool(asset.get("animationBaked"))
        options = unreal_api.FbxImportUI()
        options.import_mesh = True
        options.import_as_skeletal = has_armature
        options.import_animations = has_armature and animation_baked

        task = unreal_api.AssetImportTask()
        task.filename = str(source_file)
        task.destination_path = DESTINATION
        task.destination_name = Path(filename).stem
        task.automated = True
        task.save = True
        task.replace_existing = False
        task.options = options
        tasks.append(task)
        expected.append((asset.get("name", Path(filename).stem), filename, task))

    asset_tools = unreal_api.AssetToolsHelpers.get_asset_tools()
    asset_tools.import_asset_tasks(tasks)

    imported = []
    for name, filename, task in expected:
        paths = list(getattr(task, "imported_object_paths", []) or [])
        if not paths:
            raise RuntimeError(f"Unreal did not import the expected asset: {filename}")
        imported.append({"name": name, "sourceFile": filename, "unrealObjectPaths": paths})

    result = {
        "schemaVersion": 1,
        "sourceManifest": manifest_path.name,
        "destination": DESTINATION,
        "assets": imported,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    unreal_api.log(f"Jarvis imported {len(imported)} Blender assets into {DESTINATION}")
    return result


def main():
    try:
        import unreal
    except ImportError as exc:
        raise SystemExit("Run this script inside Unreal Editor with the Python Editor Script Plugin enabled.") from exc

    saved = Path(unreal.Paths.project_saved_dir())
    manifest_path = saved / MANIFEST_RELATIVE
    output_path = saved / OUTPUT_RELATIVE
    import_manifest(unreal, manifest_path, output_path)


if __name__ == "__main__":
    main()
