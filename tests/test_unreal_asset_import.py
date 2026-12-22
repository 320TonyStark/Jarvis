import importlib.util
import json
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "game" / "Unreal" / "Content" / "Python" / "import_jarvis_assets.py"
SPEC = importlib.util.spec_from_file_location("jarvis_unreal_asset_import", SCRIPT)
IMPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORTER)


class FakeImportTask:
    def __init__(self):
        self.imported_object_paths = []


class FakeAssetTools:
    def import_asset_tasks(self, tasks):
        for task in tasks:
            task.imported_object_paths = ["/Game/JarvisGenerated/" + task.destination_name]


class UnrealAssetImportTests(unittest.TestCase):
    def fake_unreal(self):
        return types.SimpleNamespace(
            FbxImportUI=lambda: types.SimpleNamespace(),
            AssetImportTask=FakeImportTask,
            AssetToolsHelpers=types.SimpleNamespace(get_asset_tools=lambda: FakeAssetTools()),
            log=lambda _message: None,
        )

    def test_imports_manifest_and_records_unreal_asset_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "House.fbx").write_bytes(b"fbx")
            manifest = root / "jarvis-assets.json"
            manifest.write_text(json.dumps({
                "schemaVersion": 1,
                "exportFormat": "fbx",
                "assets": [{
                    "name": "House",
                    "file": "House.fbx",
                    "hasArmature": False,
                    "animationBaked": False,
                }],
            }), encoding="utf-8")
            output = root / "ImportedAssets.json"
            result = IMPORTER.import_manifest(self.fake_unreal(), manifest, output)
            self.assertEqual(result["assets"][0]["unrealObjectPaths"], ["/Game/JarvisGenerated/House"])
            self.assertEqual(json.loads(output.read_text())["destination"], "/Game/JarvisGenerated")

    def test_rejects_manifest_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "jarvis-assets.json"
            manifest.write_text(json.dumps({
                "schemaVersion": 1,
                "exportFormat": "fbx",
                "assets": [{"name": "Bad", "file": "../outside.fbx"}],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                IMPORTER.import_manifest(self.fake_unreal(), manifest, root / "out.json")

    def test_rejects_symlinked_asset_outside_export_folder(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            external = Path(outside) / "outside.fbx"
            external.write_bytes(b"fbx")
            (root / "link.fbx").symlink_to(external)
            manifest = root / "jarvis-assets.json"
            manifest.write_text(json.dumps({
                "schemaVersion": 1,
                "exportFormat": "fbx",
                "assets": [{"name": "Link", "file": "link.fbx"}],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                IMPORTER.import_manifest(self.fake_unreal(), manifest, root / "out.json")

    def test_rejects_unsupported_manifest_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "jarvis-assets.json"
            manifest.write_text(json.dumps({
                "schemaVersion": 9, "exportFormat": "fbx", "assets": []
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                IMPORTER.import_manifest(self.fake_unreal(), manifest, root / "out.json")


if __name__ == "__main__":
    unittest.main()
