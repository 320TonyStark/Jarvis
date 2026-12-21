import tempfile
import unittest
from pathlib import Path

from scripts.live_status import priority_timeline, render


class LiveStatusTests(unittest.TestCase):
    def test_status_uses_plain_language_and_truthful_limits(self):
        report = render("generating", "direction", 2, "Creating a prototype.")
        self.assertIn("CURRENT ACTIVITY: Creating the game", report)
        self.assertIn("STUDIO: Direction", report)
        self.assertIn("ATTEMPT: 2 of 5", report)
        self.assertIn("browser smoke test only checks that the page opens", report)
        self.assertIn("not 500 parallel agents", report)

    def test_progress_bar_reports_validated_first_round_studios(self):
        report = render("generating", "art", 1, "", completed=3)
        self.assertIn("ROUND 1 PROGRESS: [######--------------] 3/10 studios validated", report)

    def test_progress_bar_clamps_invalid_counts(self):
        report = render("complete", "performance", 0, "", completed=99)
        self.assertIn("ROUND 1 PROGRESS: [####################] 10/10 studios validated", report)

    def test_estimated_time_is_labelled_as_a_planning_range(self):
        report = render("generating", "art", 1, "", completed=2)
        self.assertIn("ESTIMATED TIME FOR THIS ACTIVITY: about 10–45 minutes", report)
        self.assertIn("not measured averages or a countdown", report)

    def test_priority_timeline_separates_now_and_later(self):
        timeline = priority_timeline("judging")
        self.assertIn("1. NOW — Compare revised contenders", timeline)
        self.assertIn("2. NEXT — Human playtests", timeline)
        self.assertIn("future stages are priorities", timeline)

    def test_browser_testing_stage_is_available(self):
        report = render("browser_testing", "art", 1, "Checking the generated page.")
        self.assertIn("CURRENT ACTIVITY: Trying the game in a browser", report)
        self.assertIn("ATTEMPT: 1 of 5", report)

    def test_specialist_collaboration_stage_is_available(self):
        report = render("collaborating", "art", 2, "Four specialists are contributing.")
        self.assertIn("CURRENT ACTIVITY: Specialists are collaborating", report)
        self.assertIn("studio lead will combine their recommendations", report)

    def test_peer_review_stage_is_available(self):
        report = render("peer_review", "qa", 1, "Reviewing another studio.")
        self.assertIn("CURRENT ACTIVITY: Studios are reviewing one another", report)
        self.assertIn("not a claim of human playtesting", report)

    def test_failed_stage_does_not_expose_raw_error_as_status(self):
        report = render("failed", "qa", 0, "The run stopped.")
        self.assertIn("This attempt needs attention", report)
        self.assertIn("The workflow record will show the technical details", report)

    def test_unknown_stage_is_rejected(self):
        with self.assertRaises(ValueError):
            render("invented", "direction", 1, "")


if __name__ == "__main__":
    unittest.main()
