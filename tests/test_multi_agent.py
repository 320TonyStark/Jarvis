import tempfile
import unittest
from pathlib import Path

from orchestration.multi_agent import (
    CoordinationError, normalize_scopes, scopes_overlap,
)


class MultiAgentScopeTests(unittest.TestCase):
    def test_normalizes_explicit_paths(self):
        self.assertEqual(
            normalize_scopes(["game/Unreal/Source", "tests"]),
            ["game/Unreal/Source", "tests"],
        )

    def test_rejects_parent_traversal(self):
        with self.assertRaises(CoordinationError):
            normalize_scopes(["../outside"])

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


if __name__ == "__main__":
    unittest.main()
