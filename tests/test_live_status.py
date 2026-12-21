import unittest

from scripts.live_status import priority_timeline, render


class LiveStatusTests(unittest.TestCase):
    def test_status_uses_plain_language_and_truthful_limits(self):
        report = render("generating", "direction", 2, "Creating a prototype.")
        self.assertIn("CURRENT ACTIVITY: Creating the game", report)
        self.assertIn("STUDIO: Direction", report)
        self.assertIn("ATTEMPT: 2 of 5", report)
        self.assertIn("browser smoke test only checks that the page opens", report)
        self.assertIn("not 500 independently running AI agents", report)

    def test_browser_testing_stage_is_available(self):
        report = render("browser_testing", "art", 1, "Checking the generated page.")
        self.assertIn("CURRENT ACTIVITY: Trying the game in a browser", report)
        self.assertIn("ATTEMPT: 1 of 5", report)

    def test_failed_stage_does_not_expose_raw_error_as_status(self):
        report = render("failed", "qa", 0, "The run stopped.")
        self.assertIn("This attempt needs attention", report)
        self.assertIn("The workflow record will show the technical details", report)

    def test_estimated_time_is_shown_and_labelled_as_estimate(self):
        report = render("generating", "art", 1, "")
        self.assertIn("ESTIMATED TIME FOR THIS ACTIVITY: about 10–45 minutes", report)
        self.assertIn("not live countdowns or measured averages", report)

    def test_priority_timeline_marks_future_phases_as_planned(self):
        report = render("generating", "art", 1, "")
        self.assertIn("1. NOW — Finish the active studio", report)
        self.assertIn("3. AFTER ROUND 1 — Run deeper gameplay simulations", report)
        self.assertIn("planned priorities, not work currently proven", report)

    def test_all_done_timeline_moves_to_playtesting(self):
        report = render("all_done", "", 0, "")
        self.assertIn("First-round package validation is complete", report)
        self.assertIn("Build repeatable gameplay simulations", report)

    def test_unknown_stage_is_rejected(self):
        with self.assertRaises(ValueError):
            render("invented", "direction", 1, "")


if __name__ == "__main__":
    unittest.main()
