import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "game" / "Blender" / "scripts" / "generate_from_gamespec.py"
SPEC = importlib.util.spec_from_file_location("jarvis_gamespec_blender_generator", GENERATOR_PATH)
GENERATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GENERATOR)


class GameSpecBlenderGeneratorTests(unittest.TestCase):
    def write_spec(self, directory, payload):
        path = Path(directory) / "GameSpec.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_reads_detailed_v2_envelope_and_seed(self):
        payload = {
            "gameSpec": {
                "schemaVersion": 2,
                "seed": 1234,
                "source": {"prompt": "A city with cars and citizens"},
                "design": {"entities": [{"id": "vehicle"}, {"id": "citizen"}]},
            },
            "buildPlan": {"tasks": []},
        }
        with tempfile.TemporaryDirectory() as directory:
            spec, prompt, entities, seed = GENERATOR.read_spec(self.write_spec(directory, payload))
        self.assertEqual(spec["schemaVersion"], 2)
        self.assertEqual(prompt, "A city with cars and citizens")
        self.assertEqual([item["id"] for item in entities], ["vehicle", "citizen"])
        self.assertEqual(seed, 1234)

    def test_reads_legacy_v1_direct_spec(self):
        payload = {
            "schemaVersion": 1,
            "seed": 9,
            "source": {"prompt": "A forest adventure"},
            "design": {"entities": []},
        }
        with tempfile.TemporaryDirectory() as directory:
            spec, prompt, entities, seed = GENERATOR.read_spec(self.write_spec(directory, payload))
        self.assertEqual(spec["schemaVersion"], 1)
        self.assertEqual(prompt, "A forest adventure")
        self.assertEqual(entities, [])
        self.assertEqual(seed, 9)

    def test_rejects_unsupported_schema(self):
        payload = {"schemaVersion": 99, "source": {"prompt": "test"}, "design": {"entities": []}}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                GENERATOR.read_spec(self.write_spec(directory, payload))

    def test_rejects_boolean_seed(self):
        payload = {
            "schemaVersion": 1,
            "seed": True,
            "source": {"prompt": "test"},
            "design": {"entities": []},
        }
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                GENERATOR.read_spec(self.write_spec(directory, payload))

    def test_rejects_missing_prompt(self):
        payload = {"schemaVersion": 1, "seed": 0, "source": {}, "design": {"entities": []}}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                GENERATOR.read_spec(self.write_spec(directory, payload))

    def test_entity_count_is_bounded(self):
        payload = {
            "schemaVersion": 2,
            "seed": 1,
            "source": {"prompt": "Bounded"},
            "design": {"entities": [{"id": f"entity-{i}"} for i in range(100)]},
        }
        with tempfile.TemporaryDirectory() as directory:
            _spec, _prompt, entities, _seed = GENERATOR.read_spec(self.write_spec(directory, payload))
        self.assertEqual(len(entities), GENERATOR.MAX_ENTITIES)


if __name__ == "__main__":
    unittest.main()
