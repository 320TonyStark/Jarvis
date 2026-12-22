import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import game_pipeline


class GamePipelineTests(unittest.TestCase):
    def test_project_is_pinned_to_ue_59(self):
        text = game_pipeline.PROJECT.read_text(encoding="utf-8")
        self.assertIn('"EngineAssociation": "5.9"', text)

    def test_pipeline_sources_exist(self):
        self.assertTrue(game_pipeline.BLENDER_SCRIPT.is_file())
        self.assertTrue(game_pipeline.IMPORT_SCRIPT.is_file())

    def test_blender_resolution_prefers_environment_override(self):
        with tempfile.TemporaryDirectory() as temp:
            executable = Path(temp) / "blender"
            executable.write_text("stub", encoding="utf-8")
            with patch.dict(os.environ, {"BLENDER_EXECUTABLE": str(executable)}):
                self.assertEqual(game_pipeline.find_blender(), str(executable))

    def test_blender_manifest_drives_unreal_level_assembly(self):
        blender_source = game_pipeline.BLENDER_SCRIPT.read_text(encoding="utf-8")
        importer_source = game_pipeline.IMPORT_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("location_m", blender_source)
        self.assertIn("rotation_deg", blender_source)
        self.assertIn("new_level(level_path)", importer_source)
        self.assertIn("unreal.PlayerStart", importer_source)

    def test_unreal_editor_resolution_prefers_explicit_override(self):
        with tempfile.TemporaryDirectory() as temp:
            executable = Path(temp) / "UnrealEditor-Cmd"
            executable.write_text("stub", encoding="utf-8")
            self.assertEqual(game_pipeline.find_editor(str(executable)), str(executable))

    def test_build_tool_requires_explicit_engine_root(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(game_pipeline.build_tool())


if __name__ == "__main__":
    unittest.main()
