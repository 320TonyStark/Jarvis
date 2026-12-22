import importlib.util
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.validate_blender_pipeline import validate

ROOT = Path(__file__).resolve().parents[1]
EXPORTER_PATH = ROOT / "game" / "Blender" / "scripts" / "export_assets.py"
SPEC = importlib.util.spec_from_file_location("jarvis_blender_exporter", EXPORTER_PATH)
EXPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORTER)


class BlenderPipelineStructureTests(unittest.TestCase):
    def test_blender_to_unreal_pipeline_is_present(self):
        self.assertTrue(validate())

    def test_asset_names_are_safe_and_bounded(self):
        self.assertEqual(EXPORTER.safe_name("City Hall / Main"), "City_Hall_Main")
        self.assertEqual(len(EXPORTER.safe_name("x" * 120)), 80)
        self.assertEqual(EXPORTER.safe_name("///"), "Asset")

    def test_export_arguments_reject_invalid_scale(self):
        with self.assertRaises(SystemExit):
            EXPORTER.parse_args(["--output-dir", "out", "--scale", "0"])

    def test_exports_collection_and_writes_manifest(self):
        material = types.SimpleNamespace(name="Paint")
        mesh = types.SimpleNamespace(
            name="BuildingMesh",
            type="MESH",
            dimensions=(2.0, 3.0, 4.0),
            material_slots=[types.SimpleNamespace(material=material)],
            select_set=lambda _selected: None,
        )
        collection = types.SimpleNamespace(name="City Hall", objects=[mesh])

        def export_fbx(**kwargs):
            Path(kwargs["filepath"]).write_bytes(b"fake-fbx")

        bpy = types.SimpleNamespace(
            data=types.SimpleNamespace(collections=[collection], filepath="/source/city.blend"),
            ops=types.SimpleNamespace(
                object=types.SimpleNamespace(select_all=lambda **_kwargs: None),
                export_scene=types.SimpleNamespace(fbx=export_fbx),
            ),
            context=types.SimpleNamespace(
                view_layer=types.SimpleNamespace(objects=types.SimpleNamespace(active=None))
            ),
        )

        with tempfile.TemporaryDirectory() as directory, patch.dict("sys.modules", {"bpy": bpy}):
            self.assertEqual(EXPORTER.main(["--output-dir", directory]), 0)
            manifest_path = Path(directory) / "jarvis-assets.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["schemaVersion"], 1)
            self.assertEqual(manifest["sourceBlend"], "city.blend")
            self.assertEqual(manifest["assets"][0]["file"], "City_Hall.fbx")
            self.assertEqual(manifest["assets"][0]["objects"][0]["materials"], ["Paint"])
            self.assertTrue((Path(directory) / "City_Hall.fbx").is_file())


if __name__ == "__main__":
    unittest.main()
