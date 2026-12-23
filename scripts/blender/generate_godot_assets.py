#!/usr/bin/env python3
"""Build a detailed, weathered abandoned-neighborhood kit in Blender for Godot 4.8.

The generator creates a native .blend source, three modular building GLBs, a
combined showcase GLB, a rendered PNG preview, and a machine-readable manifest.
All geometry and materials are generated procedurally; no external assets needed.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--preview", required=True)
    return parser.parse_args(raw)


def material(name, color, roughness=0.82, metallic=0.0, weathered=True):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if weathered:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 5.5
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Roughness"].default_value = 0.78
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.19
        ramp.color_ramp.elements[0].color = (color[0]*0.48, color[1]*0.48, color[2]*0.48, 1)
        ramp.color_ramp.elements[1].position = 0.82
        ramp.color_ramp.elements[1].color = (min(color[0]*1.16,1), min(color[1]*1.16,1), min(color[2]*1.16,1), 1)
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.075
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def cube(name, location, dimensions, mat, bevel=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Worn_edge_bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted_corner_normals", "WEIGHTED_NORMAL")
    return obj


def cylinder(name, location, radius, depth, mat, vertices=12, rotation=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    if rotation:
        obj.rotation_euler = rotation
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_window(prefix, x, y, z, width, height, frame, glass, sill, rng, boarded=False):
    cube(prefix+"_glass", (x,y,z), (width,0.075,height), glass, 0.012)
    # Recessed frame, projecting sill, lintel and center mullion.
    for sx in (-1,1):
        cube(prefix+"_jamb", (x+sx*(width/2+0.055),y-0.055,z), (0.11,0.16,height+0.22), frame)
    for sz in (-1,1):
        cube(prefix+"_head_sill", (x,y-0.06,z+sz*(height/2+0.055)), (width+0.22,0.2,0.11), frame)
    cube(prefix+"_sill", (x,y-0.16,z-height/2-0.09), (width+0.34,0.36,0.12), sill)
    cube(prefix+"_mullion", (x,y-0.105,z), (0.055,0.1,height), frame, 0.008)
    if boarded:
        for i in range(3):
            cube(prefix+"_board", (x-width*0.34+i*width*0.34,y-0.19,z+rng.uniform(-0.12,0.12)),
                 (0.13,0.12,height*0.94), sill, 0.018).rotation_euler[1] = rng.uniform(-0.09,0.09)


def make_building(name, width, depth, height, wall, brick, trim, glass, metal, rng):
    objs = []
    floors = max(2, int(height/3.15))
    # Main shell and contrasting lower plinth.
    objs.append(cube(name+"_masonry_shell",(0,0,height/2),(width,depth,height),wall,0.075))
    objs.append(cube(name+"_stone_plinth",(0,0,0.42),(width+0.16,depth+0.16,0.84),trim,0.045))
    # Parapet and roof coping.
    objs.append(cube(name+"_roof",(0,0,height+0.12),(width+0.42,depth+0.42,0.24),trim))
    for x in (-width/2,width/2):
        objs.append(cube(name+"_parapet",(x,0,height+0.48),(0.24,depth+0.35,0.62),wall))
    for y in (-depth/2,depth/2):
        objs.append(cube(name+"_parapet",(0,y,height+0.48),(width+0.35,0.24,0.62),wall))
    # Brick/stone horizontal courses and facade pilasters.
    for floor in range(1,floors):
        z = floor*3.15
        objs.append(cube(name+"_belt_course",(0,-depth/2-0.11,z),(width+0.2,0.22,0.14),trim))
        for x in (-width*0.38,width*0.38):
            objs.append(cube(name+"_pilaster",(x,-depth/2-0.1,height/2),(0.22,0.22,height-0.7),brick))
    columns = max(3, int(width/2.7))
    for floor in range(floors):
        z = 1.85+floor*3.15
        for col in range(columns):
            x = -width/2+width*(col+0.5)/columns
            boarded = (floor == 0 and (col+len(name))%4 == 0)
            make_window(name+"_front_window_%d_%d"%(floor,col),x,-depth/2-0.12,z,
                        min(1.35,width/columns*0.62),1.48,trim,glass,brick,rng,boarded)
        # Side windows on both elevations.
        for side in (-1,1):
            for col in range(2):
                sy = -depth*0.28+col*depth*0.56
                make_window(name+"_side_window_%d_%d_%d"%(floor,side,col),
                    side*(width/2+0.12),sy,z,1.1,1.42,trim,glass,brick,rng,
                    floor == 0 and col == (1 if side > 0 else 0))
    # Ground-floor recessed shopfront, door, canopy and signage.
    objs.append(cube(name+"_shopfront_recess",(0,-depth/2-0.18,1.48),(2.8,0.12,2.65),metal,0.025))
    objs.append(cube(name+"_shop_door",(-0.83,-depth/2-0.28,1.18),(0.78,0.12,2.25),trim))
    objs.append(cube(name+"_shop_glazing",(0.48,-depth/2-0.29,1.5),(1.65,0.055,1.95),glass,0.01))
    objs.append(cube(name+"_awning",(0,-depth/2-0.78,2.95),(4.1,1.35,0.18),brick,0.035))
    for i in range(8):
        objs.append(cube(name+"_awning_stripe",( -1.8+i*0.52,-depth/2-0.79,3.055),(0.22,1.34,0.025),trim,0.005))
    objs.append(cube(name+"_signboard",(0,-depth/2-0.24,3.62),(3.9,0.16,0.5),trim))
    # Drainpipes, brackets, AC units, cables and fire escape details.
    for side in (-1,1):
        x=side*(width/2-0.38)
        objs.append(cylinder(name+"_rain_pipe",(x,-depth/2-0.22,height/2),0.075,height,metal,10))
        for z in range(1,int(height),3):
            objs.append(cube(name+"_pipe_bracket",(x,-depth/2-0.3,z),(0.34,0.12,0.08),trim,0.015))
    for floor in range(1,floors):
        z=1.85+floor*3.15
        if floor%2:
            objs.append(cube(name+"_rusted_ac_unit",(width/2+0.3,-depth*0.18,z-0.45),(0.62,1.0,0.68),metal,0.06))
            for k in range(5):
                objs.append(cube(name+"_ac_vent",(width/2+0.63,-depth*0.18-0.34+k*0.14,z-0.45),(0.025,0.07,0.48),trim,0.005))
    # Fire escape on one side: platforms, ladders and rails.
    for floor in range(1,floors):
        z=floor*3.15+0.15
        objs.append(cube(name+"_fire_escape_landing",(-width/2-0.65,-depth*0.05,z),(1.25,3.2,0.14),metal))
        for yy in (-depth*0.05-1.5,-depth*0.05+1.5):
            objs.append(cylinder(name+"_escape_rail",(-width/2-1.2,yy,z+0.48),0.045,1.25,metal,8,(0,math.pi/2,0)))
    # Roof clutter: vent stacks, small utility housing and aerial.
    objs.append(cube(name+"_roof_utility",(width*0.22,depth*0.2,height+0.85),(2.0,1.8,1.2),brick))
    for i in range(3):
        objs.append(cylinder(name+"_roof_vent",( -width*0.25+i*0.55,depth*0.18,height+0.72),0.16,1.15,metal,12))
    # Small cracks/stains are thin irregular dark masonry patches on facade.
    stain = material(name+"_damp_stain",(0.105,0.12,0.115),0.98,weathered=False)
    for i in range(7):
        sx=rng.uniform(-width*0.44,width*0.44)
        sz=rng.uniform(0.7,height*0.8)
        patch=cube(name+"_damp_patch",(sx,-depth/2-0.135,sz),(rng.uniform(0.12,0.42),0.018,rng.uniform(0.35,1.15)),stain,0.015)
        patch.rotation_euler[1]=rng.uniform(-0.18,0.18)
    for obj in objs:
        obj["jarvis_asset"]=name
        obj["detail_grade"]="modular_weathered_facade"
    return objs


def add_street_props(rng, concrete, metal, wood, foliage):
    props=[]
    # Dumpster, litter bins, pallets, broken boards and road-side debris.
    props.append(cube("SM_Dumpster_body",(25,-5,0.85),(3.0,1.65,1.7),metal,0.12))
    props.append(cube("SM_Dumpster_lid",(25,-5,1.78),(3.1,1.75,0.18),concrete,0.08))
    for i in range(5):
        props.append(cube("SM_Pallet_board",(20+i*0.42,-8,0.12),(0.34,1.4,0.14),wood,0.025))
    for i in range(12):
        x=rng.uniform(14,31); y=rng.uniform(-14,-3)
        piece=cube("SM_Rubble",(x,y,rng.uniform(0.08,0.22)),
                   (rng.uniform(0.12,0.55),rng.uniform(0.1,0.42),rng.uniform(0.08,0.35)),concrete,0.025)
        piece.rotation_euler[2]=rng.uniform(-math.pi,math.pi)
        props.append(piece)
    # Broken, irregular foliage clusters and branch-like limbs.
    for x,y in ((-27,-7),(-25,-5),(-29,-8)):
        props.append(cylinder("SM_Tree_trunk",(x,y,2.1),0.24,4.2,wood,9))
        for i in range(5):
            branch=cylinder("SM_Tree_branch",(x+rng.uniform(-1.0,1.0),y,3.0+i*0.22),0.075,2.0,wood,7,(0,rng.uniform(-0.9,0.9),0))
            props.append(branch)
        for i in range(9):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=rng.uniform(0.65,1.2),
                location=(x+rng.uniform(-1.7,1.7),y+rng.uniform(-1.0,1.0),4.0+rng.uniform(-0.6,1.6)))
            leaf=bpy.context.object; leaf.name="SM_Irregular_foliage"
            leaf.scale=(1.0,0.8,0.75); leaf.data.materials.append(foliage); props.append(leaf)
    return props


def render_preview(path):
    camera_data=bpy.data.cameras.new("Neighborhood_Camera")
    camera=bpy.data.objects.new("Neighborhood_Camera",camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location=(53,-72,39)
    camera.rotation_euler=(Vector((0,-2,8))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.lens=48
    bpy.context.scene.camera=camera
    light_data=bpy.data.lights.new("Overcast_Key","AREA")
    light=bpy.data.objects.new("Overcast_Key",light_data)
    bpy.context.scene.collection.objects.link(light)
    light.location=(-22,-28,42); light_data.energy=5200; light_data.shape="DISK"; light_data.size=32
    light.rotation_euler=(Vector((0,0,5))-light.location).to_track_quat("-Z","Y").to_euler()
    world=bpy.context.scene.world
    world.color=(0.18,0.2,0.22)
    scene=bpy.context.scene
    # Blender 4.x names the current renderer EEVEE Next; Blender 5.0 renamed it to EEVEE.
    available_engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
    scene.render.resolution_x=1440; scene.render.resolution_y=900; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def export_selected(path, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",
        use_selection=True,export_apply=True,export_materials="EXPORT")


def main():
    args=parse_args()
    out=Path(args.output_dir).resolve(); out.mkdir(parents=True,exist_ok=True)
    preview=Path(args.preview).resolve(); preview.parent.mkdir(parents=True,exist_ok=True)
    random.seed(20261223); rng=random.Random(20261223)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    limestone=material("M_Aged_Limestone",(0.39,0.38,0.34))
    brick=material("M_Faded_Red_Brick",(0.31,0.145,0.105))
    concrete=material("M_Stained_Concrete",(0.24,0.27,0.27))
    glass=material("M_Dirty_Glass",(0.035,0.075,0.085),0.3,0.12)
    metal=material("M_Rusted_Metal",(0.19,0.16,0.12),0.62,0.48)
    wood=material("M_Rotten_Wood",(0.19,0.15,0.105),0.94)
    trim=material("M_Weathered_Stone_Trim",(0.29,0.29,0.26))
    buildings=[
        ("SM_Lowrise",15.5,15.5,9.6,limestone),
        ("SM_Midrise",16.0,15.0,15.8,brick),
        ("SM_Corner",15.0,15.5,18.6,concrete),
    ]
    building_exports = {
        "SM_Lowrise": "SM_Lowrise.glb",
        "SM_Midrise": "SM_Midrise.glb",
        "SM_Corner": "SM_Corner.glb",
    }
    # Keep the former showcase filename as a compatibility alias for older tools.
    legacy_showcase_filename = "jarvis_modular_city.glb"
    building_objects={}
    all_objects=[]
    manifest=[]
    for index,(name,width,depth,height,wall) in enumerate(buildings):
        objs=make_building(name,width,depth,height,wall,brick,trim,glass,metal,rng)
        # Keep source scene arranged as a small Blender blockout/showcase.
        # Export each modular building at a clean local origin for Godot placement.
        export_selected(out/building_exports[name],objs)
        # Offset only the saved Blender showcase copy after the modular export.
        for obj in objs:
            obj.location.x += (index-1)*21.0
        building_objects[name]=objs
        all_objects.extend(objs)
        manifest.append({"name":name,"dimensions_m":[width,depth,height],
                         "glb":name+".glb","mesh_objects":len(objs)})
    props=add_street_props(rng,concrete,metal,wood,material("M_Olive_Foliage",(0.12,0.17,0.105),0.92))
    all_objects.extend(props)
    # Ground plane for the authored Blender preview and native .blend source.
    ground=material("M_Wet_Asphalt",(0.075,0.085,0.085),0.94)
    ground_obj=cube("Neighborhood_preview_ground",(0,-1,-0.3),(100,76,0.5),ground,0)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in all_objects+[ground_obj]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=all_objects[0]
    blend=out/"jarvis_abandoned_neighborhood.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    export_selected(out/"jarvis_abandoned_neighborhood.glb",all_objects)
    export_selected(out/legacy_showcase_filename,all_objects)
    render_preview(preview)
    manifest_data={"engine_target":"Godot 4.8","format":"glTF 2.0 binary",
        "generator":"Jarvis Blender Abandoned Neighborhood Kit","blender_version":bpy.app.version_string,
        "blend":blend.name,"showcase_glb":"jarvis_abandoned_neighborhood.glb",
        "legacy_showcase_glb":legacy_showcase_filename,
        "preview":preview.name,"buildings":manifest,
        "street_props":len(props),"features":["procedural weathered PBR materials",
        "beveled masonry facade modules","recessed framed windows and sills",
        "shopfronts and striped awnings","fire escapes and rain pipes",
        "roof utility structures","boarded windows and damp stains",
        "dumpster, pallets, rubble and irregular foliage"]}
    (out/"asset_manifest.json").write_text(json.dumps(manifest_data,indent=2)+"\n",encoding="utf-8")
    print("JARVIS_GODOT_ASSET_EXPORT_OK "+json.dumps(manifest_data))


if __name__=="__main__":
    main()
