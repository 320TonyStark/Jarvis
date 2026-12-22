#!/usr/bin/env python3
"""Render a deterministic inspection PNG from the generated Jarvis city .blend."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    values = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    return parser.parse_args(values)


def main():
    args = parse_args()
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("The Blender project contains no mesh objects")

    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    center = (minimum + maximum) * 0.5
    span = max(maximum.x - minimum.x, maximum.y - minimum.y, maximum.z - minimum.z, 1.0)

    camera_data = bpy.data.cameras.new("Jarvis_Inspection_Camera")
    camera = bpy.data.objects.new("Jarvis_Inspection_Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + Vector((span * 1.25, -span * 1.65, span * 1.05))
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = span * 2.15
    scene.camera = camera

    light_data = bpy.data.lights.new("Jarvis_Inspection_Key", "AREA")
    light = bpy.data.objects.new("Jarvis_Inspection_Key", light_data)
    scene.collection.objects.link(light)
    light.location = center + Vector((span * 0.1, -span, span * 1.8))
    light_data.energy = max(1800.0, span * span * 8.0)
    light_data.shape = "DISK"
    light_data.size = span * 0.8
    light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()

    if scene.world:
        scene.world.color = (0.12, 0.12, 0.12)
        if scene.world.use_nodes:
            background = scene.world.node_tree.nodes.get("Background")
            if background:
                background.inputs["Color"].default_value = (0.18, 0.2, 0.24, 1.0)
                background.inputs["Strength"].default_value = 0.45

    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {
        item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items
    } else "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(Path(args.output).resolve())
    Path(args.output).resolve().parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("JARVIS_BLENDER_PREVIEW_OK " + str(Path(args.output).resolve()))


if __name__ == "__main__":
    main()
