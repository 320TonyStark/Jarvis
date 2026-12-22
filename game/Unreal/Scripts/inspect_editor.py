"""Collect machine-readable metadata from the currently loaded Unreal Editor level.

Run from Unreal Editor's Python console or with -ExecutePythonScript.
"""
import json
import os
from collections import Counter

import unreal


def main():
    output = os.environ.get(
        "JARVIS_EDITOR_INSPECTION_PATH",
        os.path.join(os.path.dirname(__file__), "..", "Artifacts", "UnrealEditor", "editor_inspection.json"),
    )
    output = os.path.abspath(output)
    os.makedirs(os.path.dirname(output), exist_ok=True)

    world = unreal.EditorLevelLibrary.get_editor_world()
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    counts = Counter(actor.get_class().get_name() for actor in actors)
    rows = []
    for actor in actors[:5000]:
        try:
            location = actor.get_actor_location()
            bounds_origin, bounds_extent = actor.get_actor_bounds(False)
            rows.append({
                "label": actor.get_actor_label(),
                "class": actor.get_class().get_name(),
                "location_cm": [round(location.x, 2), round(location.y, 2), round(location.z, 2)],
                "bounds_origin_cm": [round(bounds_origin.x, 2), round(bounds_origin.y, 2), round(bounds_origin.z, 2)],
                "bounds_extent_cm": [round(bounds_extent.x, 2), round(bounds_extent.y, 2), round(bounds_extent.z, 2)],
            })
        except Exception as exc:
            rows.append({"label": actor.get_actor_label(), "class": actor.get_class().get_name(),
                         "inspection_error": type(exc).__name__})

    report = {
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "level": world.get_path_name() if world else None,
        "actor_count": len(actors),
        "actor_count_reported": len(rows),
        "actor_class_counts": dict(counts),
        "actors": rows,
        "truncated": len(actors) > len(rows),
    }
    with open(output, "w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\\n")
    unreal.log("JARVIS_EDITOR_INSPECTION_OK " + json.dumps({
        "path": output, "actor_count": len(actors), "level": report["level"]
    }))


main()
