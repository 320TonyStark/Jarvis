import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import game_pipeline

class GodotPipelineTests(unittest.TestCase):
    def test_project_targets_godot_48_compatibility(self):
        config=game_pipeline.PROJECT_FILE.read_text(encoding="utf-8")
        self.assertIn('"4.8"',config)
        self.assertIn('"gl_compatibility"',config)
        self.assertNotIn("Unreal",config)

    def test_godot_project_has_playable_scene_and_scripts(self):
        self.assertTrue((game_pipeline.PROJECT_DIR/"scenes"/"main.tscn").is_file())
        self.assertTrue((game_pipeline.PROJECT_DIR/"scripts"/"player_controller.gd").is_file())
        self.assertTrue((game_pipeline.PROJECT_DIR/"scripts"/"city_world.gd").is_file())

    def test_godot_resolution_prefers_environment_override(self):
        with tempfile.TemporaryDirectory() as temp:
            exe=Path(temp)/"godot"
            exe.write_text("stub",encoding="utf-8")
            with patch.dict(os.environ,{"GODOT_EXECUTABLE":str(exe)}):
                self.assertEqual(game_pipeline.find_godot(),str(exe.resolve()))

    def test_blender_resolution_prefers_environment_override(self):
        with tempfile.TemporaryDirectory() as temp:
            exe=Path(temp)/"blender"
            exe.write_text("stub",encoding="utf-8")
            with patch.dict(os.environ,{"BLENDER_EXECUTABLE":str(exe)}):
                self.assertEqual(game_pipeline.find_blender(),str(exe.resolve()))

    def test_godot_missing_has_actionable_error(self):
        with patch.object(game_pipeline,"find_godot",return_value=None):
            with self.assertRaisesRegex(RuntimeError,"Godot 4.8 not found"):
                game_pipeline._godot_or_error()

    def test_blender_generator_exports_glb_not_fbx(self):
        source=game_pipeline.BLENDER_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("export_format=\"GLB\"",source)
        self.assertIn("jarvis_modular_city.glb",source)
        self.assertNotIn("export_scene.fbx",source)

    def test_smoke_run_rejects_unbounded_frame_count(self):
        self.assertEqual(game_pipeline.main(["run","--frames","999999"]),2)

    def test_validate_detects_godot_script_errors(self):
        with patch.object(game_pipeline,"_godot_or_error",return_value="godot"):
            with patch.object(game_pipeline,"run",return_value="SCRIPT ERROR: invalid script"):
                with self.assertRaisesRegex(RuntimeError,"validation reported"):
                    game_pipeline.validate(SimpleNamespace(godot=None))

    def test_validate_accepts_clean_editor_output(self):
        with patch.object(game_pipeline,"_godot_or_error",return_value="godot"):
            with patch.object(game_pipeline,"run",return_value="Godot Engine v4.8.stable"):
                self.assertEqual(game_pipeline.validate(SimpleNamespace(godot=None)),0)

    def test_generate_assets_requires_all_outputs_and_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            glb=root/"city.glb"; manifest=root/"manifest.json"; preview=root/"preview.png"
            with patch.object(game_pipeline,"find_blender",return_value="blender"), \
                 patch.object(game_pipeline,"ASSET_DIR",root), \
                 patch.object(game_pipeline,"ARTIFACTS",root), \
                 patch.object(game_pipeline,"GLB_PATH",glb), \
                 patch.object(game_pipeline,"MANIFEST_PATH",manifest), \
                 patch.object(game_pipeline,"PREVIEW_PATH",preview), \
                 patch.object(game_pipeline,"run",return_value="missing marker"):
                with self.assertRaisesRegex(RuntimeError,"completion marker"):
                    game_pipeline.generate_assets(SimpleNamespace(blender=None))

    def test_build_requires_existing_export_preset(self):
        with patch.object(game_pipeline,"_godot_or_error",return_value="godot"):
            with patch.object(game_pipeline,"PROJECT_DIR",Path(tempfile.gettempdir())):
                with self.assertRaisesRegex(RuntimeError,"Export preset"):
                    game_pipeline.build(SimpleNamespace(godot=None,preset="missing",output="game"))

if __name__=="__main__":
    unittest.main()
