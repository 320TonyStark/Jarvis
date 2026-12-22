#!/usr/bin/env python3
"""Create a deterministic modular city kit and binary glTF for Godot."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy

def parse_args():
    raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--preview", required=True)
    return parser.parse_args(raw)

def mat(name, color, roughness=0.78, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material

def cube(name, location, dimensions, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        modifier = obj.modifiers.new("SoftEdges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new("WeightedNormals", "WEIGHTED_NORMAL")
    return obj

def make_building(name, width, depth, height, wall, trim, glass, accent):
    made = [
        cube(name+"_Shell", (0,0,height/2), (width,depth,height), wall, 0.07),
        cube(name+"_Roof", (0,0,height+0.12), (width+0.2,depth+0.2,0.24), trim),
        cube(name+"_Base", (0,0,0.16), (width+0.25,depth+0.25,0.32), trim),
        cube(name+"_Entry", (0,-depth/2-0.06,1.15), (1.35,0.12,2.3), accent),
    ]
    floors = max(2, int(height/3.1))
    columns = max(2, int(width/2.1))
    for floor in range(floors):
        z = 1.7 + floor*3.0
        for column in range(columns):
            x = -width/2 + (column+0.5)*width/columns
            made.append(cube(name+"_Window_%02d_%02d"%(floor,column),
                (x,-depth/2-0.065,z),(min(1.05,width/columns*0.62),0.1,1.25),glass,0.018))
    for obj in made:
        obj["jarvis_asset"] = name
        obj["jarvis_role"] = obj.name.replace(name+"_","")
    return made

def render_preview(path):
    from mathutils import Vector
    ground = mat("PreviewGround",(0.065,0.085,0.095))
    cube("PreviewGround",(0,0,-0.35),(100,70,0.5),ground,0)
    camera_data = bpy.data.cameras.new("PreviewCamera")
    camera = bpy.data.objects.new("PreviewCamera",camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location=(42,-62,36)
    camera.rotation_euler=(Vector((0,0,7))-camera.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.scene.camera=camera
    light_data=bpy.data.lights.new("PreviewSun","AREA")
    light=bpy.data.objects.new("PreviewSun",light_data)
    bpy.context.scene.collection.objects.link(light)
    light.location=(-20,-25,38)
    light_data.energy=4800
    light_data.shape="DISK"
    light_data.size=24
    light.rotation_euler=(Vector((0,0,5))-light.location).to_track_quat("-Z","Y").to_euler()
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.render.resolution_x=1280
    scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="Standard"
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

def main():
    args=parse_args()
    out=Path(args.output_dir).resolve()
    out.mkdir(parents=True,exist_ok=True)
    preview=Path(args.preview).resolve()
    preview.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    limestone=mat("M_Limestone",(0.58,0.54,0.45))
    brick=mat("M_Terracotta",(0.43,0.20,0.14))
    concrete=mat("M_Concrete",(0.23,0.28,0.31))
    glass=mat("M_Glass",(0.045,0.16,0.22),0.24,0.22)
    brass=mat("M_Brass",(0.62,0.39,0.14),0.36,0.55)
    assets=[]
    groups=[("SM_Lowrise",(-18,0),12,10,8,limestone),
            ("SM_Midrise",(0,0),14,12,18,brick),
            ("SM_Corner",(19,0),11,11,12,concrete)]
    manifest_objects=[]
    for name,(gx,gy),width,depth,height,wall in groups:
        made=make_building(name,width,depth,height,wall,concrete,glass,brass)
        for obj in made:
            obj.location.x+=gx
            obj.location.y+=gy
            assets.append(obj)
            manifest_objects.append({"name":obj.name,"asset":name,
                "location_m":[round(float(v),4) for v in obj.location],
                "rotation_deg":[round(math.degrees(float(v)),4) for v in obj.rotation_euler]})
    bpy.ops.object.select_all(action="DESELECT")
    for obj in assets: obj.select_set(True)
    bpy.context.view_layer.objects.active=assets[0]
    blend=out/"jarvis_modular_city.blend"
    glb=out/"jarvis_modular_city.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",
        use_selection=True,export_apply=True,export_materials="EXPORT")
    render_preview(preview)
    manifest={"engine_target":"Godot 4.8","format":"glTF 2.0 binary",
        "generator":"Jarvis Blender City Asset Generator","blender_version":bpy.app.version_string,
        "blend":blend.name,"glb":glb.name,"preview":preview.name,
        "mesh_object_count":len(assets),"assets":[g[0] for g in groups],
        "objects":manifest_objects}
    (out/"asset_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print("JARVIS_GODOT_ASSET_EXPORT_OK "+json.dumps(manifest))

if __name__=="__main__":
    main()
