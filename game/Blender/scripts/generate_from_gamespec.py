#!/usr/bin/env python3
"""Create deterministic, editable Blender asset kits from a Jarvis GameSpec.

Run with:
  blender --background --python generate_from_gamespec.py -- --spec GameSpec.json --output-dir Generated
Then run export_assets.py against the saved .blend to create FBX + manifest.
Uses only Blender's bundled Python API; no network or external packages.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

MAX_SPEC_BYTES = 2 * 1024 * 1024
MAX_ENTITIES = 24
MAX_ASSETS_PER_KIND = 12


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, help="GameSpec v1/v2 JSON or detailed export envelope")
    parser.add_argument("--output-dir", required=True, help="Directory for generated .blend source")
    parser.add_argument("--seed", type=int, help="Override the GameSpec seed")
    args = parser.parse_args(argv)
    if args.seed is not None and not 0 <= args.seed <= 0xFFFFFFFF:
        parser.error("--seed must be an unsigned 32-bit integer")
    return args


def safe_name(value):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(value)).strip("_")[:64] or "Asset"


def read_spec(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file() or path.stat().st_size <= 0 or path.stat().st_size > MAX_SPEC_BYTES:
        raise ValueError("GameSpec is missing, empty, or larger than 2 MiB.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("GameSpec root must be an object.")
    spec = data.get("gameSpec", data)
    if not isinstance(spec, dict) or spec.get("schemaVersion") not in (1, 2):
        raise ValueError("Expected GameSpec schema version 1 or 2.")
    prompt = spec.get("source", {}).get("prompt")
    design = spec.get("design")
    if not isinstance(prompt, str) or not prompt.strip() or not isinstance(design, dict):
        raise ValueError("GameSpec requires source.prompt and design.")
    entities = design.get("entities", [])
    if not isinstance(entities, list):
        raise ValueError("design.entities must be an array.")
    seed = spec.get("seed", 0)
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0 or seed > 0xFFFFFFFF:
        raise ValueError("GameSpec seed must be an unsigned 32-bit integer.")
    return spec, prompt, entities[:MAX_ENTITIES], seed


def link_to_collection(obj, collection):
    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def material(bpy, name, color, metallic=0.0, roughness=0.72):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def primitive(bpy, collection, kind, name, location, scale, mat, rotation=None):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=location)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1, depth=2, location=location)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1, radius2=0.05, depth=2, location=location)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2, location=location)
    obj = link_to_collection(bpy.context.object, collection)
    obj.name = safe_name(name)
    obj.dimensions = scale
    if rotation:
        obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_entity_kit(bpy, collection, entity_id, evidence, rng, mats, index):
    x = (index % 4) * 7.0
    y = (index // 4) * 7.0
    base = (x, y, 0.0)
    primary, secondary, accent = mats
    kind = entity_id.lower()
    if kind in ("building", "room", "field"):
        height = 3.0 + rng.random() * 5.0
        primitive(bpy, collection, "cube", kind + "_shell", (x, y, height / 2), (4.8, 4.8, height), primary)
        if kind != "field":
            for floor in range(max(1, int(height // 2))):
                for side in (-1, 1):
                    for offset in (-1.4, 0, 1.4):
                        primitive(bpy, collection, "cube", "window", (x + offset, y + side * 2.42, 1.2 + floor * 2), (0.65, 0.08, 0.8), accent)
        else:
            for row in range(3):
                primitive(bpy, collection, "cube", "field_row", (x, y - 1.5 + row * 1.5, 0.16), (4.3, 0.16, 0.3), secondary)
    elif kind in ("tree",):
        primitive(bpy, collection, "cylinder", "trunk", (x, y, 1.0), (0.45, 0.45, 2.0), secondary)
        primitive(bpy, collection, "sphere", "canopy", (x, y, 3.0), (3.2, 3.2, 3.0), primary)
    elif kind in ("vehicle",):
        primitive(bpy, collection, "cube", "vehicle_body", (x, y, 0.9), (4.2, 1.9, 0.85), primary)
        primitive(bpy, collection, "cube", "vehicle_cabin", (x - 0.25, y, 1.65), (2.1, 1.55, 0.85), accent)
        for dx in (-1.35, 1.35):
            for dy in (-0.98, 0.98):
                primitive(bpy, collection, "cylinder", "wheel", (x + dx, y + dy, 0.42), (0.72, 0.28, 0.72), secondary, (math.pi / 2, 0, 0))
    elif kind in ("citizen", "opponent", "guardian", "animal"):
        primitive(bpy, collection, "cylinder", "body", (x, y, 1.0), (0.85, 0.7, 1.6), primary)
        primitive(bpy, collection, "sphere", "head", (x, y, 2.05), (0.82, 0.82, 0.82), accent)
        for dx in (-0.52, 0.52):
            primitive(bpy, collection, "cylinder", "leg", (x + dx, y, 0.25), (0.28, 0.3, 0.8), secondary)
    elif kind in ("crop",):
        for row in range(3):
            for col in range(3):
                px, py = x - 1.2 + col * 1.2, y - 1.2 + row * 1.2
                primitive(bpy, collection, "cylinder", "stem", (px, py, 0.55), (0.08, 0.08, 1.1), secondary)
                primitive(bpy, collection, "sphere", "grain", (px, py, 1.12), (0.3, 0.3, 0.48), accent)
    elif kind in ("door",):
        primitive(bpy, collection, "cube", "door_frame", (x, y, 1.5), (2.6, 0.3, 3.0), secondary)
        primitive(bpy, collection, "cube", "door_panel", (x, y - 0.18, 1.45), (2.15, 0.18, 2.75), primary)
        primitive(bpy, collection, "sphere", "handle", (x + 0.75, y - 0.35, 1.4), (0.16, 0.16, 0.16), accent)
    elif kind in ("checkpoint", "relic", "clue"):
        primitive(bpy, collection, "cube", "marker_base", (x, y, 0.25), (2.0, 2.0, 0.5), secondary)
        primitive(bpy, collection, "sphere", "marker", (x, y, 1.35), (1.1, 1.1, 1.1), accent)
    elif kind == "road":
        primitive(bpy, collection, "cube", "road_segment", (x, y, 0.05), (9.0, 3.5, 0.1), secondary)
        primitive(bpy, collection, "cube", "road_marking", (x, y, 0.12), (5.0, 0.12, 0.025), accent)
    else:
        primitive(bpy, collection, "cube", kind + "_core", (x, y, 1.0), (2.0, 2.0, 2.0), primary)
        primitive(bpy, collection, "sphere", kind + "_detail", (x, y, 2.2), (0.9, 0.9, 0.9), accent)


def main(argv=None):
    try:
        import bpy
    except ImportError as exc:
        raise SystemExit("Run this script with Blender's Python interpreter (bpy is unavailable).") from exc

    raw_args = sys.argv[sys.argv.index("--") + 1:] if argv is None and "--" in sys.argv else (argv or [])
    args = parse_args(raw_args)
    spec, prompt, entities, spec_seed = read_spec(args.spec)
    seed = args.seed if args.seed is not None else spec_seed
    rng = random.Random(seed)

    # Start from a clean generated scene without touching user scenes outside this process.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.users == 0:
            bpy.data.collections.remove(collection)

    root = bpy.context.scene.collection
    root.name = "JarvisGenerated"
    palette = [
        material(bpy, "Jarvis_Material_Primary", (0.12, 0.34, 0.42), 0.18),
        material(bpy, "Jarvis_Material_Secondary", (0.07, 0.11, 0.16), 0.12),
        material(bpy, "Jarvis_Material_Accent", (0.28, 0.85, 0.72), 0.28, 0.32),
    ]
    generated = []
    used = set()
    for entity in entities:
        if not isinstance(entity, dict):
            continue
        entity_id = safe_name(entity.get("id", "entity")).lower()
        if not entity_id or entity_id in used:
            continue
        used.add(entity_id)
        collection = bpy.data.collections.new("Jarvis_" + entity_id)
        root.children.link(collection)
        evidence = entity.get("evidence", [])
        evidence = [str(item)[:80] for item in evidence[:8]] if isinstance(evidence, list) else []
        count = max(1, min(MAX_ASSETS_PER_KIND, len(evidence) or 1))
        for index in range(count):
            create_entity_kit(bpy, collection, entity_id, evidence, rng, palette, index)
        generated.append({"entityId": entity_id, "collection": collection.name, "instances": count})

    if not generated:
        collection = bpy.data.collections.new("Jarvis_environment")
        root.children.link(collection)
        create_entity_kit(bpy, collection, "environment", [], rng, palette, 0)
        generated.append({"entityId": "environment", "collection": collection.name, "instances": 1})

    scene = bpy.context.scene
    scene["jarvis_source_prompt"] = prompt[:2000]
    scene["jarvis_seed"] = int(seed)
    scene["jarvis_asset_manifest"] = json.dumps(generated, sort_keys=True)
    scene.render.fps = 30

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    blend_path = output_dir / ("Jarvis_Generated_" + format(seed, "08x") + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("JARVIS_GENERATION_RESULT " + json.dumps({
        "blend": str(blend_path),
        "seed": seed,
        "promptLength": len(prompt),
        "assetKinds": len(generated),
        "instances": sum(item["instances"] for item in generated),
        "collections": generated,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
