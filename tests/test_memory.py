import tempfile
import unittest
from pathlib import Path

from intelligence.memory import retrieve_project_memory


class ProjectMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "shared-memory").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_retrieves_relevant_markdown_sections(self):
        (self.root / "shared-memory" / "DECISIONS.md").write_text(
            "# Decision Log\n\n"
            "## Cancellation and artifact publication\n"
            "Cancellation must serialize with artifact publication in a SQLite transaction.\n\n"
            "## Agent roster\n"
            "Five specialist identities are used in each studio cycle.",
            encoding="utf-8",
        )
        result = retrieve_project_memory(
            "worker cancellation during artifact publication",
            project_root=self.root,
        )
        self.assertIn("Cancellation and artifact publication", result)
        self.assertIn("SQLite transaction", result)
        self.assertNotIn("Agent roster", result)
        self.assertIn("shared-memory/DECISIONS.md", result)

    def test_memory_output_respects_character_budget(self):
        (self.root / "shared-memory" / "LESSONS.md").write_text(
            "# Queue performance\n\n" + ("queue worker latency benchmark " * 100),
            encoding="utf-8",
        )
        result = retrieve_project_memory(
            "queue worker latency benchmark",
            project_root=self.root,
            max_chars=180,
        )
        self.assertLessEqual(len(result), 180)

    def test_symlinked_memory_file_is_never_read(self):
        secret = self.root / "outside-private-file.md"
        secret.write_text("# Private token\n\nnot for model context", encoding="utf-8")
        (self.root / "shared-memory" / "DECISIONS.md").symlink_to(secret)
        self.assertEqual(
            retrieve_project_memory("private token", project_root=self.root),
            "",
        )

    def test_memory_retrieval_works_without_descriptor_relative_open_support(self):
        from unittest.mock import patch

        (self.root / "shared-memory" / "DECISIONS.md").write_text(
            "# Worker memory\n\nWorkers must retrieve curated shared memory.",
            encoding="utf-8",
        )
        with patch("intelligence.memory.os.supports_dir_fd", set()):
            result = retrieve_project_memory("curated shared memory", project_root=self.root)
        self.assertIn("curated shared memory", result)

    def test_memory_file_symlink_swap_between_check_and_open_is_rejected(self):
        import os
        from unittest.mock import patch

        target = self.root / "shared-memory" / "DECISIONS.md"
        target.write_text("# Public\n\nHarmless project notes.", encoding="utf-8")
        secret = self.root / "outside-private-file.md"
        secret.write_text("# Private\n\nDo not include this private content.", encoding="utf-8")
        real_open = os.open
        swapped = False

        def swap_before_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if path == "DECISIONS.md" and not swapped:
                swapped = True
                target.unlink()
                target.symlink_to(secret)
            return real_open(path, flags, *args, **kwargs)

        with patch("intelligence.memory.os.open", side_effect=swap_before_open) as mocked_open:
            with patch("intelligence.memory.os.supports_dir_fd", {mocked_open}):
                result = retrieve_project_memory("private content", project_root=self.root)
        self.assertTrue(swapped)
        self.assertNotIn("Do not include this private content", result)

    def test_oversized_memory_file_is_ignored(self):
        (self.root / "shared-memory" / "LESSONS.md").write_text(
            "# Huge section\n\n" + ("secretless oversized content " * 1000),
            encoding="utf-8",
        )
        self.assertEqual(
            retrieve_project_memory("oversized content", project_root=self.root),
            "",
        )

    def test_empty_or_stopword_only_query_returns_no_memory(self):
        (self.root / "shared-memory" / "DECISIONS.md").write_text(
            "# Decision\n\nQueue workers use SQLite.", encoding="utf-8"
        )
        self.assertEqual(retrieve_project_memory("", project_root=self.root), "")
        self.assertEqual(retrieve_project_memory("and with the", project_root=self.root), "")


if __name__ == "__main__":
    unittest.main()
