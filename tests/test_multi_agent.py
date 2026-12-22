import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestration.multi_agent import (
    CoordinationError, MultiAgentCoordinator, normalize_scopes, scopes_overlap,
)


class GitRepository:
    def __init__(self, root):
        self.root = Path(root)
        self.run("init", "-q")
        self.run("config", "user.email", "tests@example.invalid")
        self.run("config", "user.name", "Jarvis Tests")
        (self.root / "README.md").write_text("baseline\\n", encoding="utf-8")
        self.run("add", "README.md")
        self.run("commit", "-qm", "initial commit")

    def run(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True, capture_output=True, text=True,
        )


class MultiAgentScopeTests(unittest.TestCase):
    def test_normalizes_explicit_paths(self):
        self.assertEqual(
            normalize_scopes(["game/Unreal/Source", "tests"]),
            ["game/Unreal/Source", "tests"],
        )

    def test_rejects_parent_traversal(self):
        for path in ("../outside", "game//source", "game/./source", "game\\\\source"):
            with self.subTest(path=path), self.assertRaises(CoordinationError):
                normalize_scopes([path])

    def test_rejects_credential_and_git_metadata_scopes(self):
        for path in (".env", ".git", "src/.env.production", "config/secrets"):
            with self.subTest(path=path), self.assertRaises(CoordinationError):
                normalize_scopes([path])

    def test_rejects_wildcards(self):
        with self.assertRaises(CoordinationError):
            normalize_scopes(["game/**/*.cpp"])

    def test_rejects_redundant_nested_scopes(self):
        with self.assertRaises(CoordinationError):
            normalize_scopes(["game", "game/Unreal"])

    def test_detects_exact_and_parent_child_conflicts(self):
        self.assertTrue(scopes_overlap(["game/Source"], ["game/Source"]))
        self.assertTrue(scopes_overlap(["game"], ["game/Source"]))
        self.assertFalse(scopes_overlap(["tests"], ["game/Source"]))

    def test_agent_ids_are_bounded_slugs(self):
        from orchestration.multi_agent import _safe_id
        self.assertEqual(_safe_id("claude-1", "agent_id"), "claude-1")
        with self.assertRaises(CoordinationError):
            _safe_id("../claude", "agent_id")


class MultiAgentWorktreeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.git = GitRepository(self.root)
        self.manager = MultiAgentCoordinator(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_separate_branch_and_worktree(self):
        assignment = self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        worktree = Path(assignment["worktree"])
        self.assertTrue(worktree.is_dir())
        self.assertEqual(assignment["branch"], "agents/claude/vehicle-ai-001")
        self.assertEqual(
            self.git.run("worktree", "list", "--porcelain").stdout.count("worktree "),
            2,
        )

    def test_rejects_overlapping_active_ownership(self):
        self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        with self.assertRaisesRegex(CoordinationError, "File ownership conflict"):
            self.manager.create("chatgpt", "vehicle-review-001", ["game"])

    def test_allows_disjoint_agents_concurrently(self):
        first = self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        second = self.manager.create("chatgpt", "qa-001", ["tests"])
        self.assertNotEqual(first["worktree"], second["worktree"])
        self.assertNotEqual(first["branch"], second["branch"])

    def test_validates_tracked_and_untracked_changes(self):
        assignment = self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        worktree = Path(assignment["worktree"])
        (worktree / "game/vehicles").mkdir(parents=True)
        (worktree / "game/vehicles/vehicle.py").write_text("vehicle = True\\n")
        (worktree / "tests").mkdir()
        (worktree / "tests/test_escape.py").write_text("assert True\\n")
        report = self.manager.validate("vehicle-ai-001")
        self.assertFalse(report["valid"])
        self.assertEqual(report["unauthorized_files"], ["tests/test_escape.py"])

    def test_validates_allowed_untracked_file(self):
        assignment = self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        worktree = Path(assignment["worktree"])
        (worktree / "game/vehicles").mkdir(parents=True)
        (worktree / "game/vehicles/vehicle.py").write_text("vehicle = True\\n")
        report = self.manager.validate("vehicle-ai-001")
        self.assertTrue(report["valid"])
        self.assertEqual(report["unauthorized_files"], [])


    def test_agent_can_read_and_write_only_reserved_files(self):
        assignment = self.manager.create("claude", "feature-001", ["game/feature"])
        result = self.manager.write_files("feature-001", [
            {"path": "game/feature/feature.py", "content": "value = 42\\n"},
        ])
        self.assertEqual(result["status"], "written_uncommitted")
        read = self.manager.read_file("feature-001", "game/feature/feature.py")
        self.assertEqual(read["content"], "value = 42\\n")
        with self.assertRaisesRegex(CoordinationError, "outside this agent"):
            self.manager.write_files("feature-001", [
                {"path": "tests/test_escape.py", "content": "assert True"},
            ])

    def test_agent_file_tools_reject_traversal_and_symlinks(self):
        assignment = self.manager.create("claude", "feature-001", ["game/feature"])
        with self.assertRaises(CoordinationError):
            self.manager.write_files("feature-001", [
                {"path": "game/feature/../../outside.py", "content": "bad"},
            ])
        worktree = Path(assignment["worktree"])
        worktree.mkdir(exist_ok=True)
        outside = self.root / "outside"
        outside.mkdir()
        (worktree / "game").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(CoordinationError, "symbolic link"):
            self.manager.write_files("feature-001", [
                {"path": "game/feature/escape.py", "content": "bad"},
            ])

    def test_agent_file_tools_block_nested_credentials(self):
        self.manager.create("claude", "feature-001", ["config"])
        with self.assertRaisesRegex(CoordinationError, "Protected credential"):
            self.manager.write_files("feature-001", [
                {"path": "config/.env", "content": "SECRET=not-for-agents"},
            ])

    def test_agent_write_limits_and_duplicate_paths(self):
        self.manager.create("claude", "feature-001", ["game/feature"])
        with self.assertRaisesRegex(CoordinationError, "Duplicate file path"):
            self.manager.write_files("feature-001", [
                {"path": "game/feature/a.py", "content": "a"},
                {"path": "game/feature/a.py", "content": "b"},
            ])
        with self.assertRaisesRegex(CoordinationError, "40 KB"):
            self.manager.write_files("feature-001", [
                {"path": "game/feature/a.py", "content": "x" * 40001},
            ])

    def test_diff_includes_scope_validation(self):
        self.manager.create("claude", "feature-001", ["game/feature"])
        self.manager.write_files("feature-001", [
            {"path": "game/feature/a.py", "content": "value = 1\\n"},
        ])
        report = self.manager.diff("feature-001")
        self.assertTrue(report["validation"]["valid"])
        self.assertIn("game/feature/a.py", report["patch"])

    def test_rejects_duplicate_task_id(self):
        self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        with self.assertRaisesRegex(CoordinationError, "already been assigned"):
            self.manager.create("chatgpt", "vehicle-ai-001", ["tests"])

    def test_releases_reservation_without_deleting_worktree(self):
        assignment = self.manager.create("claude", "vehicle-ai-001", ["game/vehicles"])
        self.manager.release("vehicle-ai-001")
        second = self.manager.create("chatgpt", "qa-001", ["game/vehicles"])
        self.assertTrue(Path(assignment["worktree"]).is_dir())
        self.assertTrue(Path(second["worktree"]).is_dir())


if __name__ == "__main__":
    unittest.main()
