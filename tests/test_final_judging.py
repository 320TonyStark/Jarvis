import unittest

from scripts.final_judging import WEIGHTS, calculate_weighted_total, read_judging_evidence, validate_scorecard


class FinalJudgingTests(unittest.TestCase):
    def test_weighted_total_uses_all_rubric_weights(self):
        scores = {
            key: {"score": 10, "evidence": "design-only", "justification": "Evidence is described in the design."}
            for key in WEIGHTS
        }
        self.assertEqual(sum(WEIGHTS.values()), 100)
        self.assertEqual(calculate_weighted_total(scores), 100.0)

    def test_performance_and_subjective_claims_cannot_be_marked_verified(self):
        scores = {
            key: {"score": 7, "evidence": "verified", "justification": "A concise evidence-based explanation."}
            for key in WEIGHTS
        }
        value = {"studio": "art", "scores": scores, "strengths": [], "risks": [], "recommendation": "Needs human review."}
        result = validate_scorecard(__import__("json").dumps(value), "art", "No human or hardware test evidence.")
        self.assertEqual(result["scores"]["performance_scalability"]["evidence"], "unknown")
        self.assertEqual(result["scores"]["fun_engagement"]["evidence"], "design-only")

    def test_judging_evidence_rejects_symlinked_source_files(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "art"
            (folder / "src").mkdir(parents=True)
            outside = root / "private.js"
            outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
            (folder / "src" / "main.js").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "symbolic-link"):
                read_judging_evidence(folder)

    def test_judging_evidence_rejects_symlinked_source_files(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "art"
            (folder / "src").mkdir(parents=True)
            outside = root / "private.js"
            outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
            (folder / "src" / "main.js").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "symbolic-link"):
                read_judging_evidence(folder)

    def test_rejects_missing_rubric_categories(self):
        with self.assertRaisesRegex(ValueError, "exact rubric"):
            validate_scorecard('{"studio":"art","scores":{}}', "art", "")


if __name__ == "__main__":
    unittest.main()
