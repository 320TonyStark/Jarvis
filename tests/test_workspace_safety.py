import tempfile
import unittest
from pathlib import Path

from orchestration.workspace_safety import read_workspace_text, write_workspace_text


class WorkspaceSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_reads_bounded_workspace_text(self):
        write_workspace_text(self.root, "art/CONCEPT.md", "A safe contender concept.")
        self.assertEqual(
            read_workspace_text(self.root, "art/CONCEPT.md", max_chars=10),
            "A safe con",
        )

    def test_rejects_symlinked_read_target(self):
        outside = self.root / "private.md"
        outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
        (self.root / "art").mkdir()
        (self.root / "art" / "CONCEPT.md").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            read_workspace_text(self.root, "art/CONCEPT.md", max_chars=100)

    def test_rejects_symlinked_parent_directory(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "CONCEPT.md").write_text("PRIVATE MATERIAL", encoding="utf-8")
        (self.root / "art").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            read_workspace_text(self.root, "art/CONCEPT.md", max_chars=100)

    def test_rejects_traversal_paths(self):
        with self.assertRaisesRegex(ValueError, "Unsafe workspace-relative path"):
            read_workspace_text(self.root, "../private.md", max_chars=100)

    def test_ignores_oversized_evidence(self):
        write_workspace_text(self.root, "art/large.md", "x" * 100)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            read_workspace_text(self.root, "art/large.md", max_chars=100, max_bytes=20)

    def test_atomic_write_refuses_symlink_target(self):
        outside = self.root / "private.md"
        outside.write_text("KEEP THIS", encoding="utf-8")
        (self.root / "art").mkdir()
        (self.root / "art" / "REPORT.md").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            write_workspace_text(self.root, "art/REPORT.md", "overwrite attempt")
        self.assertEqual(outside.read_text(encoding="utf-8"), "KEEP THIS")

    def test_atomic_write_refuses_symlink_parent(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "art").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            write_workspace_text(self.root, "art/REPORT.md", "overwrite attempt")


if __name__ == "__main__":
    unittest.main()
