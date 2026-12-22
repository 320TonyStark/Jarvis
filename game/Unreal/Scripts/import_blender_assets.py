"""Unreal Editor Python entry point for importing Jarvis Blender FBX exports.

Run by scripts/game_pipeline.py. Requires Unreal's Python Editor Script Plugin.
"""
import json
import os
import unreal


def main():
    source = os.environ.get("JARVIS_FBX_PATH")
    destination = os.environ.get("JARVIS_IMPORT_DEST", "/Game/Generated/City")
    if not source or not os.path.isfile(source):
        raise RuntimeError("JARVIS_FBX_PATH must point to an existing Blender FBX export.")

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

    unreal.EditorAssetLibrary.save_directory(destination, only_if_is_dirty=False, recursive=True)
    result = {
        "status": "imported",
        "source": source,
        "destination": destination,
        "assets": imported,
        "count": len(imported),
    }
    unreal.log("JARVIS_UNREAL_IMPORT_OK " + json.dumps(result))


main()
