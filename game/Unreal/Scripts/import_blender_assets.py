"""Import Blender FBX assets and assemble a starter city level in Unreal Editor.

Invoked by scripts/game_pipeline.py through UnrealEditor-Cmd.
"""
import json
import os
import unreal


def main():
    source = os.environ.get("JARVIS_FBX_PATH")
    manifest_path = os.environ.get("JARVIS_MANIFEST_PATH")
    destination = os.environ.get("JARVIS_IMPORT_DEST", "/Game/Generated/City")
    level_path = os.environ.get("JARVIS_LEVEL_PATH", "/Game/Generated/Maps/BlenderCity_Demo")
    if not source or not os.path.isfile(source):
        raise RuntimeError("JARVIS_FBX_PATH must point to an existing Blender FBX export.")
    if not manifest_path or not os.path.isfile(manifest_path):
        raise RuntimeError("JARVIS_MANIFEST_PATH must point to the Blender asset manifest.")

    with open(manifest_path, "r", encoding="utf-8") as stream:
        manifest = json.load(stream)

    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = destination
    task.automated = True
    task.replace_existing = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_materials = True
    options.import_textures = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    options.static_mesh_import_data.combine_meshes = False
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    task.options = options

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = list(task.imported_object_paths or [])
    if not imported:
        raise RuntimeError("Unreal completed the FBX task but returned no imported assets.")

    by_name = {path.rsplit("/", 1)[-1].split(".", 1)[0]: path for path in imported}
    missing = [obj["name"] for obj in manifest.get("objects", []) if obj["name"] not in by_name]
    if missing:
        raise RuntimeError("Imported FBX is missing manifest meshes: " + ", ".join(missing))

    # Build a real editable level from Blender-authored transforms (meters -> UE centimeters).
    unreal.EditorLevelLibrary.new_level(level_path)
    plane = unreal.load_asset("/Engine/BasicShapes/Plane.Plane")
    if plane:
        ground = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, -15.0), unreal.Rotator(0.0, 0.0, 0.0)
        )
        ground.static_mesh_component.set_static_mesh(plane)
        ground.set_actor_scale3d(unreal.Vector(120.0, 120.0, 1.0))

    placed = []
    for item in manifest.get("objects", []):
        x, y, z = item["location_m"]
        roll, pitch, yaw = item["rotation_deg"]
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(x * 100.0, y * 100.0, z * 100.0),
            unreal.Rotator(pitch, yaw, roll),
        )
        mesh = unreal.load_asset(by_name[item["name"]])
        if not mesh:
            raise RuntimeError("Could not load imported static mesh: " + item["name"])
        actor.static_mesh_component.set_static_mesh(mesh)
        sx, sy, sz = item["scale"]
        actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
        actor.set_actor_label(item["name"])
        placed.append(item["name"])

    unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PlayerStart, unreal.Vector(0.0, -2400.0, 180.0), unreal.Rotator(0.0, 90.0, 0.0)
    )
    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorAssetLibrary.save_directory(destination, only_if_is_dirty=False, recursive=True)
    unreal.EditorAssetLibrary.save_directory(level_path.rsplit("/", 1)[0], only_if_is_dirty=False, recursive=True)

    result = {
        "status": "imported_and_assembled",
        "source": source,
        "destination": destination,
        "level": level_path,
        "imported_asset_count": len(imported),
        "placed_mesh_count": len(placed),
        "player_start": True,
    }
    unreal.log("JARVIS_UNREAL_IMPORT_OK " + json.dumps(result))


main()
