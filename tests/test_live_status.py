import tempfile
import unittest
from pathlib import Path

from scripts.live_status import render


class LiveStatusTests(unittest.TestCase):
    def test_status_uses_plain_language_and_truthful_limits(self):
        report = render("generating", "direction", 2, "Creating a prototype.")
        self.assertIn("CURRENT ACTIVITY: Creating the game", report)
        self.assertIn("STUDIO: Direction", report)
        self.assertIn("ATTEMPT: 2 of 5", report)
        self.assertIn("does not prove the game runs correctly in a browser", report)
        self.assertIn("not 500 independently running AI agents", report)

    def test_failed_stage_does_not_expose_raw_error_as_status(self):
        report = render("failed", "qa", 0, "The run stopped.")
        self.assertIn("This attempt needs attention", report)
        self.assertIn("The workflow record will show the technical details", report)

    def test_unknown_stage_is_rejected(self):
        with self.assertRaises(ValueError):
            render("invented", "direction", 1, "")


if __name__ == "__main__":
    unittest.main()
