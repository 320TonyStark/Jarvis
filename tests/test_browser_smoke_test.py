import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import browser_smoke_test


class BrowserSmokeCliTests(unittest.TestCase):
    def test_successful_browser_check_writes_report(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "PLAYTEST_REPORT.md"
            with patch(
                "sys.argv",
                ["browser_smoke_test.py", "--studio", "art", "--report", str(report_path)],
            ), patch.object(
                browser_smoke_test,
                "run_browser_check",
                return_value=(True, "# Browser Smoke Test\n\n- **Result:** PASS\n"),
            ):
                self.assertEqual(browser_smoke_test.main(), 0)
            self.assertEqual(
                report_path.read_text(encoding="utf-8"),
                "# Browser Smoke Test\n\n- **Result:** PASS\n",
            )

    def test_browser_failure_report_uses_real_line_breaks(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "PLAYTEST_REPORT.md"
            with patch(
                "sys.argv",
                ["browser_smoke_test.py", "--studio", "art", "--report", str(report_path)],
            ), patch.object(
                browser_smoke_test,
                "run_browser_check",
                side_effect=RuntimeError("Chromium could not launch"),
            ):
                self.assertEqual(browser_smoke_test.main(), 1)
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("\n- **Result:** FAIL\n", report)
            self.assertIn("RuntimeError: Chromium could not launch", report)
            self.assertNotIn("\\n", report)


if __name__ == "__main__":
    unittest.main()
