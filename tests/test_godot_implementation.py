import json
import tempfile
import unittest
from pathlib import Path

from scripts.run_godot_implementation import (
    implement, publish_validated_changes, validate_requested_paths,
)


class FakeBackend:
    model = "fake-local"

    def __init__(self, package, during_generate=None):
        self.package = package
        self.during_generate = during_generate

    def generate(self, prompt):
        self.prompt = prompt
        if self.during_generate:
            self.during_generate()
        return json.dumps(self.package)


class GodotImplementationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name) / "Godot"
        (self.project / "scripts").mkdir(parents=True)
        (self.project / "project.godot").write_text(
            '[application]\nconfig/name="Test"\n', encoding="utf-8"
        )
        self.source = self.project / "scripts" / "player_controller.gd"
        self.source.write_text("extends CharacterBody3D\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def package(self, content="extends CharacterBody3D\n# improved movement\n"):
        return {
            "summary": "Improved the player controller implementation.",
            "files": [{"path": "scripts/player_controller.gd", "content": content}],
        }

    def test_path_allowlist_rejects_unapproved_files(self):
        with self.assertRaisesRegex(ValueError, "allowlist"):
            validate_requested_paths(["project.godot"], self.project)

    def test_symlinked_source_directory_is_rejected(self):
        scripts = self.project / "scripts"
        moved = self.project / "scripts-real"
        scripts.rename(moved)
        scripts.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            validate_requested_paths(["scripts/player_controller.gd"], self.project)

    def test_symlinks_are_preserved_for_sandbox_validation(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("must not be copied", encoding="utf-8")
        (self.project / "linked-assets").symlink_to(outside, target_is_directory=True)

        def reject_symlink(staging):
            self.assertTrue((staging / "linked-assets").is_symlink())
            raise RuntimeError("sandbox rejected symbolic link")

        with self.assertRaisesRegex(RuntimeError, "symbolic link"):
            implement(
                "Improve movement.",
                ["scripts/player_controller.gd"],
                self.project,
                backend=FakeBackend(self.package()),
                validator=reject_symlink,
            )
        self.assertEqual(self.source.read_text(), "extends CharacterBody3D\\n")

    def test_missing_source_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            validate_requested_paths(["scripts/game_state.gd"], self.project)

    def test_validated_package_is_staged_then_published(self):
        seen = {}

        def validator(staging):
            seen["content"] = (staging / "scripts/player_controller.gd").read_text()
            self.assertTrue((staging / "project.godot").is_file())
            return {"status": "passed", "checks": ["headless_scene_smoke"]}

        result = implement(
            "Improve movement responsiveness.",
            ["scripts/player_controller.gd"],
            self.project,
            backend=FakeBackend(self.package()),
            validator=validator,
        )
        self.assertIn("improved movement", seen["content"])
        self.assertEqual(result["status"], "published")
        self.assertEqual(result["changed_paths"], ["scripts/player_controller.gd"])
        self.assertEqual(self.source.read_text(), self.package()["files"][0]["content"])

    def test_malformed_model_envelope_gets_one_repair_attempt(self):
        class RepairingBackend:
            model = "fake-local"

            def __init__(self, valid_package):
                self.responses = ["{}", json.dumps(valid_package)]
                self.calls = 0

            def generate(self, _prompt):
                response = self.responses[self.calls]
                self.calls += 1
                return response

        backend = RepairingBackend(self.package())
        result = implement(
            "Improve movement.",
            ["scripts/player_controller.gd"],
            self.project,
            backend=backend,
            validator=lambda _staging: {"status": "passed"},
        )
        self.assertEqual(backend.calls, 2)
        self.assertEqual(result["status"], "published")

    def test_validation_failure_does_not_publish(self):
        original = self.source.read_text()

        def reject(_staging):
            raise RuntimeError("sandbox rejected project")

        with self.assertRaisesRegex(RuntimeError, "sandbox rejected"):
            implement(
                "Improve movement.",
                ["scripts/player_controller.gd"],
                self.project,
                backend=FakeBackend(self.package()),
                validator=reject,
            )
        self.assertEqual(self.source.read_text(), original)

    def test_concurrent_source_change_is_not_overwritten(self):
        def change_source():
            self.source.write_text("user edit in progress\n", encoding="utf-8")

        with self.assertRaisesRegex(RuntimeError, "Source changed"):
            implement(
                "Improve movement.",
                ["scripts/player_controller.gd"],
                self.project,
                backend=FakeBackend(self.package(), during_generate=change_source),
                validator=lambda _staging: {"status": "passed"},
            )
        self.assertEqual(self.source.read_text(), "user edit in progress\n")

    def test_package_cannot_return_an_extra_path(self):
        package = self.package()
        package["files"].append({
            "path": "project.godot", "content": '[application]\nconfig/name="Injected"\n'
        })
        with self.assertRaisesRegex(ValueError, "exact approved"):
            implement(
                "Improve movement.",
                ["scripts/player_controller.gd"],
                self.project,
                backend=FakeBackend(package),
                validator=lambda _staging: {"status": "passed"},
            )


if __name__ == "__main__":
    unittest.main()
