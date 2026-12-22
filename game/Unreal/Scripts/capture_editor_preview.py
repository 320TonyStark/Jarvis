"""Capture the active Unreal Editor viewport to Jarvis' artifact directory.

Run this inside the interactive Unreal Editor (not UnrealEditor-Cmd/headless).
The AutomationScheduler yields until Unreal finishes the high-resolution capture.
"""
import json
import os
import unreal

OUTPUT = os.environ.get(
    "JARVIS_UNREAL_PREVIEW_PATH",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Artifacts",
                                 "UnrealEditor", "Unreal_Editor_Preview.png")),
)
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)


@unreal.AutomationScheduler.add_latent_command
def capture_active_editor_viewport():
    cameras = unreal.EditorFilterLibrary.by_class(
        unreal.EditorLevelLibrary.get_all_level_actors(), unreal.CameraActor
    )
    camera = cameras[0] if cameras else None
    task = unreal.AutomationLibrary.take_high_res_screenshot(
        1280, 720, OUTPUT, camera=camera, delay=0.25, force_game_view=True
    )
    if not task.is_valid_task():
        unreal.log_error("JARVIS_UNREAL_PREVIEW_FAILED screenshot task was invalid")
        return
    while not task.is_task_done():
        yield
    if os.path.isfile(OUTPUT) and os.path.getsize(OUTPUT) > 0:
        unreal.log("JARVIS_UNREAL_PREVIEW_OK " + json.dumps({
            "path": OUTPUT, "bytes": os.path.getsize(OUTPUT), "width": 1280, "height": 720
        }))
    else:
        unreal.log_error("JARVIS_UNREAL_PREVIEW_FAILED screenshot file was not created")
