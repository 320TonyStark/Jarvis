import tempfile
import unittest
from pathlib import Path

from scripts.run_revision_round import build_revision_payload


class RevisionRoundTests(unittest.TestCase):
    def test_revision_task_uses_peer_review_and_requires_complete_updated_files(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "art"
            folder.mkdir()
            for name in ("CONCEPT.md", "DESIGN.md", "README.md", "TEST_PLAN.md",
                         "TEAM_DECISION.md", "REVISION_LOG.md"):
                (folder / name).write_text(name + " evidence", encoding="utf-8")
            (folder / "PEER_REVIEW.md").write_text(
                "REVIEW STATUS: COMPLETED\nImprove onboarding.", encoding="utf-8"
            )
            payload = build_revision_payload("art", folder, 1)
            self.assertEqual(payload["phase"], "evidence_based_revision")
            self.assertIn("Improve onboarding.", payload["brief"])
            self.assertIn("TEAM_DECISION.md evidence", payload["brief"])
            self.assertIn("REVISION_LOG.md", payload["required_deliverables"])
            self.assertNotIn("PEER_REVIEW.md", payload["required_deliverables"])

    def test_revision_rejects_symlinked_source_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "art"
            folder.mkdir()
            outside = root / "private.md"
            outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
            (folder / "CONCEPT.md").symlink_to(outside)
            (folder / "PEER_REVIEW.md").write_text(
                "REVIEW STATUS: COMPLETED\\nEvidence-based review.",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "symbolic-link"):
                build_revision_payload("art", folder, 1)

    def test_revision_rejects_symlinked_source_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "art"
            folder.mkdir()
            outside = root / "private.md"
            outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
            (folder / "CONCEPT.md").symlink_to(outside)
            (folder / "PEER_REVIEW.md").write_text(
                "REVIEW STATUS: COMPLETED\nEvidence-based review.",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "symbolic-link"):
                build_revision_payload("art", folder, 1)

    def test_revision_requires_completed_peer_review(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "art"
            folder.mkdir()
            (folder / "PEER_REVIEW.md").write_text("PENDING", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not marked complete"):
                build_revision_payload("art", folder, 1)


if __name__ == "__main__":
    unittest.main()
