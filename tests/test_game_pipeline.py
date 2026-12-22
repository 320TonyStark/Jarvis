import os
import tempfile
import unittest
from types import SimpleNamespace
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

    def test_build_tool_resolves_macos_build_script(self):
        with tempfile.TemporaryDirectory() as temp:
            script = Path(temp) / "Engine" / "Build" / "BatchFiles" / "Mac" / "Build.sh"
            script.parent.mkdir(parents=True)
            script.write_text("stub", encoding="utf-8")
            with patch.dict(os.environ, {"UE_ROOT": temp}, clear=True):
                with patch("scripts.game_pipeline.platform.system", return_value="Darwin"):
                    self.assertEqual(game_pipeline.build_tool(), str(script))


    def test_generate_assets_requires_preview_png(self):
        with tempfile.TemporaryDirectory() as temp:
            export = Path(temp)
            fbx = export / "city.fbx"
            manifest = export / "manifest.json"
            preview = export / "preview.png"
            def fake_run(*args, **kwargs):
                fbx.write_bytes(b"fbx")
                manifest.write_text("{}", encoding="utf-8")
                return "JARVIS_BLENDER_EXPORT_OK {}"
            with patch.object(game_pipeline, "find_blender", return_value="blender"):
                with patch.object(game_pipeline, "EXPORT_DIR", export):
                    with patch.object(game_pipeline, "FBX_PATH", fbx):
                        with patch.object(game_pipeline, "MANIFEST_PATH", manifest):
                            with patch.object(game_pipeline, "PREVIEW_PATH", preview):
                                with patch.object(game_pipeline, "run", side_effect=fake_run):
                                    with self.assertRaisesRegex(RuntimeError, "preview PNG"):
                                        game_pipeline.generate_assets(SimpleNamespace(blender=None))

    def test_generate_assets_passes_when_all_outputs_exist(self):
        with tempfile.TemporaryDirectory() as temp:
            export = Path(temp)
            fbx, manifest, preview = export / "city.fbx", export / "manifest.json", export / "preview.png"
            def fake_run(*args, **kwargs):
                fbx.write_bytes(b"fbx")
                manifest.write_text("{}", encoding="utf-8")
                preview.write_bytes(b"png")
                return "JARVIS_BLENDER_EXPORT_OK {}"
            with patch.object(game_pipeline, "find_blender", return_value="blender"):
                with patch.object(game_pipeline, "EXPORT_DIR", export):
                    with patch.object(game_pipeline, "FBX_PATH", fbx):
                        with patch.object(game_pipeline, "MANIFEST_PATH", manifest):
                            with patch.object(game_pipeline, "PREVIEW_PATH", preview):
                                with patch.object(game_pipeline, "run", side_effect=fake_run):
                                    self.assertEqual(game_pipeline.generate_assets(SimpleNamespace(blender=None)), 0)


    def test_build_tool_resolves_all_supported_platforms(self):
        layouts = {
            "Windows": ("Engine/Build/BatchFiles/Build.bat", "Win64"),
            "Linux": ("Engine/Build/BatchFiles/Linux/Build.sh", "Linux"),
            "Darwin": ("Engine/Build/BatchFiles/Mac/Build.sh", "Mac"),
        }
        with tempfile.TemporaryDirectory() as temp:
            for system, (relative, target) in layouts.items():
                with self.subTest(system=system):
                    script = Path(temp) / relative
                    script.parent.mkdir(parents=True, exist_ok=True)
                    script.write_text("stub", encoding="utf-8")
                    with patch.dict(os.environ, {"UE_ROOT": temp}, clear=True):
                        self.assertEqual(game_pipeline.build_tool(system), str(script))
                        self.assertEqual(game_pipeline.platform_config(system)["ue_platform"], target)

    def test_unsupported_platform_has_no_build_tool(self):
        with patch.dict(os.environ, {"UE_ROOT": "/fake/engine"}, clear=True):
            self.assertIsNone(game_pipeline.build_tool("FreeBSD"))

    def test_import_requires_unreal_completion_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            fbx = Path(temp) / "city.fbx"
            manifest = Path(temp) / "manifest.json"
            fbx.write_bytes(b"fbx")
            manifest.write_text('{"objects": []}', encoding="utf-8")
            with patch.object(game_pipeline, "FBX_PATH", fbx):
                with patch.object(game_pipeline, "MANIFEST_PATH", manifest):
                    with patch.object(game_pipeline, "PROJECT", Path(temp) / "EpicGame.uproject"):
                        with patch.object(game_pipeline, "find_editor", return_value="UnrealEditor-Cmd"):
                            with patch.object(game_pipeline, "run", return_value="LogInit: Engine exit requested"):
                                with self.assertRaisesRegex(RuntimeError, "JARVIS_UNREAL_IMPORT_OK"):
                                    game_pipeline.import_assets(SimpleNamespace(destination="/Game/Generated/City", unreal_editor=None))

if __name__ == "__main__":
    unittest.main()
