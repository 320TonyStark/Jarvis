#!/usr/bin/env python3
"""Export Blender collections as Unreal-ready FBX assets plus a JSON manifest.

Run with:
  blender --background scene.blend --python export_assets.py -- --output-dir ./Incoming
This file is intended for Blender's bundled Python (bpy), not system Python.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, help="Directory for FBX files and manifest")
    parser.add_argument("--collection", help="Export only this exact collection name")
    parser.add_argument("--scale", type=float, default=1.0, help="FBX unit scale multiplier")
    parser.add_argument("--no-animation", action="store_true", help="Do not bake animation")
    args = parser.parse_args(argv)
    if args.scale <= 0 or args.scale > 1000:
        parser.error("--scale must be greater than 0 and at most 1000")
    return args


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")
    return cleaned[:80] or "Asset"


def object_metadata(obj):
    dimensions = [round(float(value), 5) for value in obj.dimensions]
    materials = sorted({
        slot.material.name
        for slot in obj.material_slots
        if slot.material is not None
    })
    return {
        "name": obj.name,
        "type": obj.type,
        "dimensions": dimensions,
        "materials": materials,
    }


def export_collection(bpy, collection, output_dir, scale, bake_animation, filename):
    objects = sorted(
        (obj for obj in collection.objects if obj.type in {"MESH", "ARMATURE", "EMPTY"}),
        key=lambda obj: obj.name.casefold(),
    )
    if not objects:
        return None

    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]

    destination = output_dir / filename
    bpy.ops.export_scene.fbx(
        filepath=str(destination),
        use_selection=True,
        object_types={"MESH", "ARMATURE", "EMPTY"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        global_scale=scale,
        add_leaf_bones=False,
        bake_anim=bake_animation,
        path_mode="AUTO",
    )
    if not destination.is_file():
        raise RuntimeError(f"Blender did not create the expected FBX: {destination}")
    return {
        "name": collection.name,
        "file": filename,
        "hasArmature": any(obj.type == "ARMATURE" for obj in objects),
        "animationBaked": bake_animation and any(obj.type == "ARMATURE" for obj in objects),
        "objects": [object_metadata(obj) for obj in objects],
    }


def main(argv=None):
    try:
        import bpy
    except ImportError as exc:
        raise SystemExit("Run this script with Blender's Python interpreter (bpy is unavailable).") from exc

    args = parse_args(sys.argv[sys.argv.index("--") + 1:] if argv is None and "--" in sys.argv else (argv or []))
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    collections = sorted(bpy.data.collections, key=lambda item: item.name.casefold())
    if args.collection:
        collections = [item for item in collections if item.name == args.collection]
        if not collections:
            raise SystemExit(f"Collection not found: {args.collection}")

    exported = []
    used_filenames = set()
    for collection in collections:
        if not any(obj.type in {"MESH", "ARMATURE", "EMPTY"} for obj in collection.objects):
            continue
        base = safe_name(collection.name)
        filename = base + ".fbx"
        suffix = 2
        while filename.casefold() in used_filenames:
            filename = f"{base}_{suffix:02d}.fbx"
            suffix += 1
        used_filenames.add(filename.casefold())
        record = export_collection(
            bpy, collection, output_dir, args.scale, not args.no_animation, filename
        )
        if record is not None:
            exported.append(record)

    if not exported:
        raise SystemExit("No mesh, armature, or empty objects were found in exportable collections.")

    manifest = {
        "schemaVersion": 1,
        "sourceBlend": Path(bpy.data.filepath).name if bpy.data.filepath else "unsaved.blend",
        "exportFormat": "fbx",
        "scale": args.scale,
        "assets": exported,
    }
    manifest_path = output_dir / "jarvis-assets.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Jarvis exported {len(exported)} assets to {output_dir}")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
