import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from orchestration import godot_sandbox as sandbox


class GodotSandboxTests(unittest.TestCase):
    def make_project(self, root):
        project = Path(root) / "project"
        project.mkdir()
        (project / "project.godot").write_text(
            '[application]\nconfig/name="Sandbox Test"\n', encoding="utf-8"
        )
        (project / "main.gd").write_text("extends Node\n", encoding="utf-8")
        return project

    def test_requires_project_descriptor(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            project.mkdir()
            with self.assertRaisesRegex(sandbox.GodotSandboxError, "project.godot"):
                sandbox._check_project_tree(project)

    def test_rejects_symlinked_files(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            outside = Path(temp) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            (project / "linked.txt").symlink_to(outside)
            with self.assertRaisesRegex(sandbox.GodotSandboxError, "Symbolic links"):
                sandbox._check_project_tree(project)

    def test_rejects_generated_godot_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            (project / ".godot").mkdir()
            with self.assertRaisesRegex(sandbox.GodotSandboxError, "metadata"):
                sandbox._check_project_tree(project)

    def test_bubblewrap_command_hides_home_and_unshares_network(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            command = sandbox._sandbox_command(project, "/opt/Godot", "/usr/bin/bwrap")
            self.assertIn("--unshare-all", command)
            self.assertIn("--clearenv", command)
            self.assertIn("--tmpfs", command)
            self.assertIn("/home/sandbox", command)
            self.assertIn("--ro-bind", command)
            self.assertIn("/source", command)
            self.assertIn("/opt/godot", command)
            self.assertNotIn(str(Path.home()), command)
            self.assertIn("JARVIS_TEST_SCRIPT", command)

    def test_behavior_test_is_run_inside_the_sandbox(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            tests = project / "tests"
            tests.mkdir()
            (tests / "feature_test.gd").write_text(
                "extends SceneTree\nfunc _initialize() -> void:\n\tassert(true)\n\tquit(0)\n",
                encoding="utf-8",
            )
            calls = [
                SimpleNamespace(returncode=0, stdout="4.8.stable.official\n"),
                SimpleNamespace(returncode=0, stdout="behavior test passed\n"),
            ]
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", side_effect=calls) as run:
                result = sandbox.validate_godot_project(
                    project, test_script="tests/feature_test.gd"
                )
            self.assertIn("behavior_test_script", result["checks"])
            self.assertEqual(result["behavior_test"], "tests/feature_test.gd")
            command = run.call_args.args[0]
            self.assertIn("tests/feature_test.gd", command)

    def test_rejects_unsafe_or_missing_behavior_test(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            with self.assertRaisesRegex(sandbox.GodotSandboxError, "traverse directories"):
                sandbox._validate_test_script(project, "../outside.gd")
            with self.assertRaisesRegex(sandbox.GodotSandboxError, "existing in-project"):
                sandbox._validate_test_script(project, "tests/missing.gd")

    def test_validation_runs_version_then_one_sandboxed_command(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            calls = [
                SimpleNamespace(returncode=0, stdout="4.8.stable.official\n"),
                SimpleNamespace(returncode=0, stdout="Godot editor scan complete\n"),
            ]
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", side_effect=calls) as run:
                result = sandbox.validate_godot_project(project)
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["checks"], ["editor_import_validation", "headless_scene_smoke"])
            self.assertEqual(run.call_count, 2)
            self.assertIn("--unshare-all", run.call_args.args[0])

    def test_rejects_wrong_godot_version_without_running_project(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", return_value=SimpleNamespace(
                     returncode=0, stdout="4.3.stable\n"
                 )) as run:
                with self.assertRaisesRegex(sandbox.GodotSandboxError, "requires Godot 4.8"):
                    sandbox.validate_godot_project(project)
            self.assertEqual(run.call_count, 1)

    def test_fails_closed_when_sandbox_execution_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            calls = [
                SimpleNamespace(returncode=0, stdout="4.8.stable\n"),
                SimpleNamespace(returncode=1, stdout="bwrap: operation not permitted\n"),
            ]
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", side_effect=calls):
                with self.assertRaisesRegex(sandbox.GodotSandboxError, "exited 1"):
                    sandbox.validate_godot_project(project)

    def test_rejects_engine_errors_even_with_zero_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            calls = [
                SimpleNamespace(returncode=0, stdout="4.8.stable\n"),
                SimpleNamespace(returncode=0, stdout="SCRIPT ERROR: broken scene\n"),
            ]
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", side_effect=calls):
                with self.assertRaisesRegex(sandbox.GodotSandboxError, "engine/script error"):
                    sandbox.validate_godot_project(project)

    def test_timeout_is_reported_as_validation_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.make_project(temp)
            calls = [
                SimpleNamespace(returncode=0, stdout="4.8.stable\n"),
                __import__("subprocess").TimeoutExpired(["bwrap"], 2, output="timed out"),
            ]
            with patch.object(sandbox, "_resolve_executable", side_effect=["/opt/godot", "/usr/bin/bwrap"]), \
                 patch.object(sandbox.subprocess, "run", side_effect=calls):
                with self.assertRaisesRegex(sandbox.GodotSandboxError, "timed out"):
                    sandbox.validate_godot_project(project, timeout=2)


if __name__ == "__main__":
    unittest.main()
