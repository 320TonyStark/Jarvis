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
from mathutils import Vector, Matrix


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


def render_asset_review(path, house_objects):
    """Render the actual house and all three exported zombie variants for human review."""
    scene=bpy.context.scene
    # Rotate the Y-up house only for Blender preview; keep the exported GLB unchanged.
    house_axis_fix=Matrix.Rotation(1.5707963267948966,4,"X")
    original_house_matrices=[obj.matrix_world.copy() for obj in house_objects]
    for obj in house_objects:
        obj.matrix_world=house_axis_fix @ obj.matrix_world
    camera_data=bpy.data.cameras.new("Asset_Review_Camera")
    camera=bpy.data.objects.new("Asset_Review_Camera",camera_data)
    scene.collection.objects.link(camera)
    camera.location=(5.0,25.0,14.0)
    camera.rotation_euler=(Vector((3.0,2.0,2.2))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.lens=52
    scene.camera=camera
    light_data=bpy.data.lights.new("Asset_Review_Key","AREA")
    light=bpy.data.objects.new("Asset_Review_Key",light_data)
    scene.collection.objects.link(light)
    light.location=(-8.0,8.0,18.0)
    light_data.energy=3600
    light_data.shape="DISK"
    light_data.size=12
    light.rotation_euler=(Vector((3.0,2.0,1.5))-light.location).to_track_quat("-Z","Y").to_euler()
    world=scene.world
    world.color=(0.16,0.17,0.18)
    available_engines={item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
    scene.render.resolution_x=1800
    scene.render.resolution_y=1100
    scene.render.resolution_percentage=100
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




def make_zombie_character(name, palette, rng):
    """Create a layered, human-proportioned survivor/zombie with articulated pivots."""
    skin = material(name+"_skin", palette["skin"], 0.92)
    shirt = material(name+"_shirt", palette["shirt"], 0.96)
    cloth = material(name+"_cloth", palette["cloth"], 0.96)
    pants = material(name+"_pants", palette["pants"], 0.98)
    shoes = material(name+"_shoes", (0.055,0.052,0.047), 0.88)
    hair = material(name+"_hair", palette["hair"], 0.94)
    dark = material(name+"_dark", (0.045,0.035,0.032), 0.9, weathered=False)
    bone = material(name+"_eye", (0.72,0.68,0.56), 0.62, weathered=False)
    stain = material(name+"_stain", (0.19,0.045,0.035), 0.98, weathered=False)
    objs=[]
    def ellipsoid(label, loc, scale, mat, segments=16, rings=12):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
        obj=bpy.context.object; obj.name=name+"_"+label; obj.scale=scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.data.materials.append(mat)
        for poly in obj.data.polygons: poly.use_smooth=True
        objs.append(obj); return obj
    def box(label, loc, dims, mat, bevel=0.025):
        obj=cube(name+"_"+label,loc,dims,mat,bevel); objs.append(obj); return obj
    def rod(label, a, b, radius, mat, vertices=12):
        mid=(Vector(a)+Vector(b))*0.5
        direction=Vector(b)-Vector(a)
        obj=cylinder(name+"_"+label,mid,radius,direction.length,mat,vertices)
        obj.rotation_mode="QUATERNION"; obj.rotation_quaternion=direction.to_track_quat("Z","Y")
        objs.append(obj); return obj
    def pivot(label, loc):
        obj=bpy.data.objects.new(name+"_"+label,None); bpy.context.collection.objects.link(obj); obj.location=loc
        objs.append(obj); return obj
    # Natural head/neck and torso proportions, not a capsule-only silhouette.
    ellipsoid("Torso",(0,0,1.19),(0.235,0.145,0.34),shirt)
    ellipsoid("Pelvis",(0,0,0.83),(0.205,0.135,0.16),pants)
    ellipsoid("Neck",(0,-0.004,1.53),(0.075,0.07,0.105),skin)
    ellipsoid("Head",(0,-0.012,1.70),(0.125,0.112,0.165),skin,20,16)
    # Jaw, cheekbones, nose, ears, eye sockets and eyes face toward -Y.
    ellipsoid("Jaw",(0,-0.045,1.615),(0.105,0.095,0.075),skin)
    for side in (-1,1):
        ellipsoid("Ear",(side*0.127,-0.004,1.70),(0.028,0.042,0.055),skin)
        ellipsoid("Cheek",(side*0.066,-0.092,1.655),(0.047,0.035,0.042),skin)
        ellipsoid("EyeSocket",(side*0.047,-0.112,1.735),(0.035,0.018,0.024),dark)
        ellipsoid("Eye",(side*0.047,-0.128,1.735),(0.018,0.009,0.013),bone,12,8)
        ellipsoid("Pupil",(side*0.047,-0.136,1.735),(0.007,0.005,0.009),dark,10,8)
    ellipsoid("Nose",(0,-0.124,1.69),(0.025,0.035,0.047),skin)
    box("Mouth",(0,-0.121,1.635),(0.074,0.012,0.012),dark,0.004)
    # Uneven hair cap and individual locks.
    ellipsoid("HairCap",(0,0.006,1.824),(0.132,0.116,0.065),hair)
    for i in range(7):
        x=-0.09+i*0.03
        ellipsoid("HairLock%02d"%i,(x,-0.035,1.86+rng.uniform(-0.012,0.012)),(0.026,0.055,0.035),hair,12,8)
    # Open jacket lapels, center placket, pockets and cuffs add readable garment layers.
    box("JacketFront",(0,-0.148,1.23),(0.39,0.045,0.46),cloth,0.035)
    for side in (-1,1):
        box("Lapel",(side*0.075,-0.18,1.43),(0.105,0.035,0.17),shirt,0.018)
        box("ChestPocket",(side*0.13,-0.181,1.29),(0.095,0.018,0.09),shirt,0.012)
        box("PocketFlap",(side*0.13,-0.195,1.34),(0.105,0.018,0.025),cloth,0.006)
        for button_z in (1.38,1.29,1.20):
            ellipsoid("Button",(side*0.012,-0.185,button_z),(0.009,0.006,0.009),dark,8,6)
    # Trousers are grouped under named pivots so Godot can animate a loose gait.
    for side, label in ((-1,"LeftLegPivot"),(1,"RightLegPivot")):
        p=pivot(label,(side*0.105,0,0.76))
        thigh=ellipsoid("Thigh",(side*0.105,0,0.59),(0.105,0.115,0.25),pants)
        knee=ellipsoid("Knee",(side*0.105,-0.012,0.38),(0.088,0.10,0.09),cloth)
        shin=ellipsoid("Shin",(side*0.105,0,0.22),(0.078,0.09,0.19),pants)
        boot=box("Boot",(side*0.105,-0.045,0.075),(0.13,0.25,0.12),shoes,0.025)
        toe=box("BootToe",(side*0.105,-0.15,0.07),(0.135,0.09,0.075),shoes,0.025)
        for piece in (thigh,knee,shin,boot,toe):
            world=piece.matrix_world.copy()
            piece.parent=p
            piece.matrix_world=world
    # Articulated arm groups. The GLB keeps named pivots for Godot gait animation.
    for side, label in ((-1,"LeftArmPivot"),(1,"RightArmPivot")):
        p=pivot(label,(side*0.255,0,1.43))
        upper=ellipsoid("UpperSleeve",(side*0.075,0, -0.16),(0.085,0.095,0.19),cloth)
        upper.parent=p; upper.matrix_parent_inverse=p.matrix_world.inverted()
        fore=ellipsoid("Forearm",(side*0.105,-0.005,-0.39),(0.065,0.07,0.16),shirt)
        fore.parent=p; fore.matrix_parent_inverse=p.matrix_world.inverted()
        hand=ellipsoid("Hand",(side*0.11,-0.012,-0.55),(0.055,0.045,0.075),skin)
        hand.parent=p; hand.matrix_parent_inverse=p.matrix_world.inverted()
        for finger in range(4):
            fx=side*0.11+(finger-1.5)*0.022
            rod("Finger",(fx,-0.025,-0.59),(fx,-0.027,-0.64),0.009,skin,8)
    # Bloodied abrasions and torn fabric remain restrained, not graphic.
    ellipsoid("TempleBruise",(0.092,-0.104,1.69),(0.026,0.008,0.032),stain,10,8)
    box("TornShirt",(0.11,-0.177,1.11),(0.07,0.012,0.10),dark,0.008)
    # Parent arm pivots and all body pieces to a single export root while preserving transforms.
    root=bpy.data.objects.new(name+"_Root",None); bpy.context.collection.objects.link(root)
    for obj in list(objs):
        if obj != root and obj.parent is None:
            world=obj.matrix_world.copy(); obj.parent=root; obj.matrix_world=world
    return [root]+objs


def make_suburban_house_asset(name, wall_mat, roof_mat, trim_mat, glass_mat, rng):
    """A complete recognizable American suburban home shell with porch and yard."""
    objs=[]
    def box(label, loc, dims, mat, bevel=0.035):
        obj=cube(name+"_"+label,loc,dims,mat,bevel); objs.append(obj); return obj
    def beam(label,a,b,width,mat):
        mid=(Vector(a)+Vector(b))*0.5; direction=Vector(b)-Vector(a)
        obj=cube(name+"_"+label,mid,(width,width,direction.length),mat,0.015)
        obj.rotation_mode="QUATERNION"; obj.rotation_quaternion=direction.to_track_quat("Z","Y")
        objs.append(obj); return obj
    # Walls are split around the front door; the interior remains open.
    box("Foundation",(0,0.18,0),(12.5,0.36,11.8),trim_mat)
    box("BackWall",(0,1.9,5.65),(12,3.4,0.22),wall_mat)
    box("LeftWall",(-6,1.9,0),(0.22,3.4,11.5),wall_mat)
    box("RightWall",(6,1.9,0),(0.22,3.4,11.5),wall_mat)
    box("FrontLeft",(-3.95,1.9,-5.65),(4.1,3.4,0.22),wall_mat)
    box("FrontRight",(3.95,1.9,-5.65),(4.1,3.4,0.22),wall_mat)
    box("FrontHeader",(0,3.25,-5.65),(3.8,0.7,0.22),wall_mat)
    # Pitched roof planes.
    left=box("RoofLeft",(-3.0,4.15,0),(6.9,0.22,12.4),roof_mat)
    left.rotation_euler[1]=-0.36
    right=box("RoofRight",(3.0,4.15,0),(6.9,0.22,12.4),roof_mat)
    right.rotation_euler[1]=0.36
    box("Ridge",(0,5.35,0),(0.22,0.24,12.6),trim_mat)
    # Front gable, fascia and soffit.
    beam("GableLeft",(-6,3.55,-5.78),(0,5.35,-5.78),0.16,trim_mat)
    beam("GableRight",(0,5.35,-5.78),(6,3.55,-5.78),0.16,trim_mat)
    box("Fascia",(0,5.15,-5.83),(12.5,0.16,0.18),trim_mat)
    # Windows have inset glazing, divided lights, trim and sills.
    for wx in (-4.25,4.25):
        box("WindowGlass",(wx,2.1,-5.82),(1.65,1.45,0.055),glass_mat,0.008)
        for dx in (-0.88,0.88):
            box("WindowJamb",(wx+dx,2.1,-5.9),(0.11,1.65,0.12),trim_mat)
        for wy in (1.28,2.92):
            box("WindowRail",(wx,wy,-5.9),(1.9,0.11,0.12),trim_mat)
        box("WindowMullion",(wx,2.1,-5.92),(0.075,1.4,0.08),trim_mat,0.005)
        box("WindowSill",(wx,1.28,-6.02),(2.0,0.22,0.28),trim_mat)
    box("FrontDoor",(0,1.35,-5.82),(1.25,2.65,0.12),roof_mat)
    box("DoorInset",(0,1.52,-5.9),(0.9,1.35,0.035),wall_mat,0.015)
    box("DoorGlass",(0,2.2,-5.93),(0.34,0.55,0.025),glass_mat,0.008)
    # Porch deck, roof, posts, handrails and stairs.
    box("PorchDeck",(0,0.38,-6.8),(5.8,0.22,2.5),trim_mat)
    box("PorchRoof",(0,3.15,-6.95),(6.2,0.18,2.8),roof_mat)
    for x in (-2.65,2.65):
        box("PorchPost",(x,1.78,-8.05),(0.16,2.8,0.16),trim_mat)
        box("PorchRail",(x*0.5,0.88,-7.95),(2.8,0.1,0.1),trim_mat)
    box("FrontSteps",(0,0.16,-8.25),(3.2,0.3,0.9),trim_mat)
    # Chimney and roof vents.
    box("Chimney",(-4.5,5.15,3.3),(0.85,2.5,0.85),wall_mat)
    box("ChimneyCap",(-4.5,6.45,3.3),(1.0,0.16,1.0),trim_mat)
    # Siding courses and corner boards.
    for y in (0.55,0.85,1.15,1.45,1.75,2.05,2.35,2.65,2.95):
        box("SidingCourse",(0,y,-5.79),(11.7,0.028,0.035),trim_mat,0.004)
    for x in (-5.88,5.88):
        box("CornerBoard",(x,1.9,-5.82),(0.16,3.3,0.08),trim_mat)
    # Broken picket fence and mailbox, small shrubs.
    for side in (-1,1):
        for i in range(8):
            z=-9.5+i*0.72
            box("FencePicket",(side*7.2,0.58,z),(0.09,1.16,0.12),trim_mat,0.012)
        box("FenceRail",(side*7.2,0.36,-7.0),(0.13,0.12,5.5),trim_mat)
        box("FenceRail",(side*7.2,0.82,-7.0),(0.13,0.12,5.5),trim_mat)
    box("MailboxPost",(5.5,0.72,-10.1),(0.12,1.44,0.12),trim_mat)
    box("Mailbox",(5.5,1.45,-10.1),(0.52,0.42,0.7),roof_mat)
    for x in (-4.9,4.9):
        for i in range(4):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=0.5,location=(x+i*0.24,0.52,-7.9))
            shrub=bpy.context.object; shrub.name=name+"_Shrub"; shrub.scale=(1.2,0.8,0.9)
            shrub.data.materials.append(trim_mat); objs.append(shrub)
    for obj in objs: obj["jarvis_asset"]=name
    return objs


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
    siding=material("M_Aged_Siding",(0.36,0.34,0.29))
    roof_shingle=material("M_Faded_Roof",(0.095,0.105,0.11),0.9)
    porch_trim=material("M_Painted_Trim",(0.48,0.45,0.38),0.88)
    house_glass=material("M_Dirty_House_Glass",(0.025,0.055,0.06),0.28,0.08)
    all_objects=[]
    manifest=[]
    house_objects=make_suburban_house_asset("SM_Suburban_House",siding,roof_shingle,porch_trim,house_glass,rng)
    export_selected(out/"SM_Suburban_House.glb",house_objects)
    all_objects.extend(house_objects)
    zombie_palettes=[
        {"skin":(0.36,0.34,0.28),"shirt":(0.19,0.22,0.19),"cloth":(0.31,0.27,0.21),"pants":(0.12,0.14,0.15),"hair":(0.075,0.065,0.05)},
        {"skin":(0.42,0.35,0.29),"shirt":(0.22,0.25,0.29),"cloth":(0.38,0.32,0.25),"pants":(0.19,0.19,0.17),"hair":(0.11,0.075,0.045)},
        {"skin":(0.31,0.34,0.29),"shirt":(0.28,0.23,0.18),"cloth":(0.16,0.19,0.18),"pants":(0.13,0.15,0.18),"hair":(0.045,0.045,0.04)}
    ]
    zombie_exports=[]
    zombie_review_groups=[]
    for idx,palette in enumerate(zombie_palettes):
        zombie_name="SM_Zombie_%02d"%(idx+1)
        zombie_objects=make_zombie_character(zombie_name,palette,rng)
        export_selected(out/(zombie_name+".glb"),zombie_objects)
        zombie_exports.append(zombie_name+".glb")
        # Separate the variants for the review render; the individual GLBs stay
        # at their own clean local origins for Godot placement.
        zombie_objects[0].location.x=9.0+idx*2.4
        zombie_objects[0].rotation_euler.z=3.141592653589793
        zombie_review_groups.append(zombie_objects)
        all_objects.extend(zombie_objects)
    render_asset_review(out/"Jarvis_Asset_Review.png",house_objects)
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
        "street_props":len(props),"suburban_house":"SM_Suburban_House.glb","zombie_variants":zombie_exports,"features":["layered human zombie characters with articulated limb pivots","detailed suburban house with pitched roof, porch, windows and yard","procedural weathered PBR materials",
        "beveled masonry facade modules","recessed framed windows and sills",
        "shopfronts and striped awnings","fire escapes and rain pipes",
        "roof utility structures","boarded windows and damp stains",
        "dumpster, pallets, rubble and irregular foliage"]}
    (out/"asset_manifest.json").write_text(json.dumps(manifest_data,indent=2)+"\n",encoding="utf-8")
    print("JARVIS_GODOT_ASSET_EXPORT_OK "+json.dumps(manifest_data))


if __name__=="__main__":
    main()
