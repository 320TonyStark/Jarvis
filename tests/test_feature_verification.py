import tempfile
import unittest
from pathlib import Path

from orchestration.feature_verification import (
    FeatureVerificationError,
    load_verification_contract,
    verify_generated_files,
)


class FeatureVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        tests = self.project / "tests"
        tests.mkdir()
        (tests / "behavior.gd").write_text(
            "extends SceneTree\nfunc _initialize() -> void:\n\tassert(root != null)\n\tquit(0)\n",
            encoding="utf-8",
        )
        self.paths = ["scripts/city_hud.gd"]
        self.contract = {
            "schema_version": 1,
            "files": {
                "scripts/city_hud.gd": {
                    "required_symbols": ["_ready", "_process"],
                    "required_tokens": ["Engine.get_frames_per_second()"],
                    "forbidden_tokens": ["Clock.get_real_time", "toggle_visibility"],
                }
            },
            "behavior_test": "tests/behavior.gd",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_contract_and_independent_behavior_script_are_accepted(self):
        (self.project / "scripts").mkdir()
        contract = load_verification_contract(self.contract, self.project, self.paths)
        report = verify_generated_files([{
            "path": "scripts/city_hud.gd",
            "content": (
                "extends CanvasLayer\n"
                "func _ready() -> void:\n\tvisible = true\n"
                "func _process(_delta: float) -> void:\n"
                "\tvar fps := Engine.get_frames_per_second()\n"
            ),
        }], contract)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["behavior_test"], "tests/behavior.gd")

    def test_rejects_missing_contract_criteria(self):
        (self.project / "scripts").mkdir()
        contract = load_verification_contract(self.contract, self.project, self.paths)
        with self.assertRaisesRegex(FeatureVerificationError, "missing required tokens"):
            verify_generated_files([{
                "path": "scripts/city_hud.gd",
                "content": (
                    "extends CanvasLayer\n"
                    "func _ready() -> void:\n\tvisible = true\n"
                    "func _process(_delta: float) -> void:\n\tvar current_fps := 0\n"
                ),
            }], contract)

    def test_rejects_pass_only_function(self):
        (self.project / "scripts").mkdir()
        contract = load_verification_contract(self.contract, self.project, self.paths)
        with self.assertRaisesRegex(FeatureVerificationError, "empty/pass-only"):
            verify_generated_files([{
                "path": "scripts/city_hud.gd",
                "content": (
                    "extends CanvasLayer\n"
                    "func _ready() -> void:\n\tpass\n"
                    "func _process(_delta: float) -> void:\n"
                    "\tvar fps := Engine.get_frames_per_second()\n"
                ),
            }], contract)

    def test_behavior_test_must_be_independent(self):
        scripts = self.project / "scripts"
        scripts.mkdir()
        (scripts / "city_hud.gd").write_text("extends CanvasLayer\\n", encoding="utf-8")
        with self.assertRaisesRegex(FeatureVerificationError, "independent"):
            load_verification_contract({
                **self.contract, "behavior_test": "scripts/city_hud.gd"
            }, self.project, self.paths)

    def test_behavior_test_requires_scene_tree_and_assertion(self):
        behavior = self.project / "tests" / "behavior.gd"
        behavior.write_text(
            "extends Node\nfunc _ready() -> void:\n\tassert(true)\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(FeatureVerificationError, "SceneTree"):
            load_verification_contract(self.contract, self.project, self.paths)

        behavior.write_text(
            "extends SceneTree\nfunc _initialize() -> void:\n\tquit(0)\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(FeatureVerificationError, "assertion"):
            load_verification_contract(self.contract, self.project, self.paths)

    def test_behavior_test_ignores_assertions_inside_comments(self):
        behavior = self.project / "tests" / "behavior.gd"
        behavior.write_text(
            "extends SceneTree\n# assert(root != null)\nfunc _initialize() -> void:\n\tquit(0)\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(FeatureVerificationError, "non-trivial assertion"):
            load_verification_contract(self.contract, self.project, self.paths)

    def test_behavior_test_source_is_size_limited_before_reading(self):
        behavior = self.project / "tests" / "behavior.gd"
        behavior.write_text("extends SceneTree\n" + ("#" * (64 * 1024)), encoding="utf-8")
        with self.assertRaisesRegex(FeatureVerificationError, "64 KB"):
            load_verification_contract(self.contract, self.project, self.paths)

    def test_behavior_test_rejects_only_trivial_assertions(self):
        behavior = self.project / "tests" / "behavior.gd"
        behavior.write_text(
            "extends SceneTree\nfunc _initialize() -> void:\n\tassert(true)\n\tquit(0)\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(FeatureVerificationError, "non-trivial assertion"):
            load_verification_contract(self.contract, self.project, self.paths)

    def test_contract_must_cover_exact_selected_files(self):
        with self.assertRaisesRegex(FeatureVerificationError, "exactly match"):
            load_verification_contract(self.contract, self.project, [
                "scripts/city_hud.gd", "scripts/player_controller.gd"
            ])


if __name__ == "__main__":
    unittest.main()
