#!/usr/bin/env python3
"""Generate a small, deterministic modular city asset pack in Blender.

Run:
  blender --background --python scripts/blender/generate_city_assets.py -- --output-dir game/Unreal/Content/Generated/Exports
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy


def arguments():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(args)


def material(name, color, roughness=0.72, metallic=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def cube(name, location, dimensions, mat, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def create_building(name, width, depth, height, wall, trim, glass, accent, floors):
    made = []
    made.append(cube(name + "_Shell", (0, 0, height / 2), (width, depth, height), wall, 0.06))
    made.append(cube(name + "_RoofCap", (0, 0, height + 0.12), (width + 0.18, depth + 0.18, 0.24), trim, 0.035))
    made.append(cube(name + "_Base", (0, 0, 0.16), (width + 0.24, depth + 0.24, 0.32), trim, 0.035))
    made.append(cube(name + "_Entrance", (0, -depth / 2 - 0.035, 1.15), (1.25, 0.10, 2.25), accent, 0.025))
    made.append(cube(name + "_Canopy", (0, -depth / 2 - 0.42, 2.42), (2.0, 0.85, 0.16), accent, 0.035))
    cols = max(2, int(width // 1.8))
    for floor in range(floors):
        z = 1.05 + floor * ((height - 1.4) / max(1, floors - 1))
        for col in range(cols):
            x = -width / 2 + (col + 0.5) * width / cols
            made.append(cube(name + f"_Window_F{floor}_C{col}", (x, -depth / 2 - 0.055, z),
                              (min(0.92, width / cols * 0.62), 0.11, 0.72), glass, 0.018))
            made.append(cube(name + f"_Sill_F{floor}_C{col}", (x, -depth / 2 - 0.12, z - 0.42),
                              (min(1.02, width / cols * 0.72), 0.13, 0.08), trim, 0.012))
    # Side-wall accent bands and roof service block make silhouettes readable at distance.
    made.append(cube(name + "_SignBand", (0, -depth / 2 - 0.09, 3.05),
                     (width * 0.62, 0.12, 0.24), accent, 0.02))
    made.append(cube(name + "_RooftopPlant", (width * 0.22, depth * 0.18, height + 0.55),
                     (width * 0.24, depth * 0.28, 0.55), trim, 0.035))
    # Keep each mesh independently named for predictable Unreal import and material assignment.
    for obj in made:
        obj["jarvis_asset"] = name
        obj["jarvis_role"] = obj.name.replace(name + "_", "")
    return made


def main():
    opts = arguments()
    out = Path(opts.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    limestone = material("M_Limestone", (0.58, 0.54, 0.45))
    terracotta = material("M_Terracotta", (0.43, 0.20, 0.14))
    concrete = material("M_Concrete", (0.23, 0.28, 0.31))
    glass = material("M_DeepBlueGlass", (0.045, 0.16, 0.22), 0.22, 0.28)
    brass = material("M_WarmBrass", (0.62, 0.39, 0.14), 0.34, 0.62)

    assets = []
    assets.extend(create_building("SM_City_Lowrise_A", 12, 10, 8, limestone, concrete, glass, brass, 4))
    assets.extend(create_building("SM_City_Midrise_A", 14, 12, 18, terracotta, concrete, glass, brass, 8))
    assets.extend(create_building("SM_City_Corner_A", 11, 11, 12, concrete, limestone, glass, terracotta, 6))

    # Place the three modular exemplars side by side in the authoring scene.
    groups = {
        "SM_City_Lowrise_A": (-18, 0),
        "SM_City_Midrise_A": (0, 0),
        "SM_City_Corner_A": (19, 0),
    }
    for obj in assets:
        prefix = obj.get("jarvis_asset", "")
        x, y = groups[prefix]
        obj.location.x += x

    bpy.ops.object.select_all(action="DESELECT")
    for obj in assets:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = assets[0]

    blend_path = out / "Jarvis_Modular_City.blend"
    fbx_path = out / "Jarvis_Modular_City.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.fbx(filepath=str(fbx_path), use_selection=True,
                             object_types={"MESH"}, apply_unit_scale=True,
                             bake_space_transform=False, path_mode="COPY",
                             embed_textures=False, axis_forward="-Z", axis_up="Y")

    manifest = {
        "generator": "Jarvis Blender City Asset Generator",
        "blender_version": bpy.app.version_string,
        "assets": ["SM_City_Lowrise_A", "SM_City_Midrise_A", "SM_City_Corner_A"],
        "mesh_object_count": len(assets),
        "objects": [
            {
                "name": obj.name,
                "asset": obj.get("jarvis_asset", ""),
                "role": obj.get("jarvis_role", ""),
                "location_m": [round(float(v), 5) for v in obj.location],
                "rotation_deg": [round(math.degrees(float(v)), 5) for v in obj.rotation_euler],
                "scale": [round(float(v), 5) for v in obj.scale],
            }
            for obj in assets
        ],
        "blend": blend_path.name,
        "fbx": fbx_path.name,
        "units": "meters",
        "note": "Procedural starter art; inspect and art-direct before production use."
    }
    (out / "asset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("JARVIS_BLENDER_EXPORT_OK " + json.dumps(manifest))


if __name__ == "__main__":
    main()
