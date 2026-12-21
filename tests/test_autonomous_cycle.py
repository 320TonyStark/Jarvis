import tempfile
import unittest
from pathlib import Path

from scripts.autonomous_cycle import STUDIOS, completed_studios, next_studio, render_status

PLAYABLE_INPUT_SOURCE = "const player = { x: 0 }; window.addEventListener('keydown', (event) => { if (event.key === 'ArrowRight') player.x += 1; });"


def make_valid_contender(root: Path, studio: str) -> None:
    folder = root / studio
    for relative in (
        "CONCEPT.md", "DESIGN.md", "index.html", "src/main.js",
        "src/style.css", "README.md", "TEST_PLAN.md",
        "PLAYTEST_REPORT.md", "PEER_REVIEW.md", "REVISION_LOG.md",
    ):
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if relative == "index.html":
            content = '<link rel="stylesheet" href="src/style.css"><script src="src/main.js"></script>'
        elif relative == "src/main.js":
            content = PLAYABLE_INPUT_SOURCE
        else:
            content = "# " + relative + "\nPending or complete record.\n"
        path.write_text(content, encoding="utf-8")


class AutonomousCycleTests(unittest.TestCase):
    def test_empty_workspace_selects_first_studio(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(next_studio(temp), STUDIOS[0])

    def test_selects_first_studio_without_valid_package(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_valid_contender(root, STUDIOS[0])
            self.assertEqual(next_studio(root), STUDIOS[1])

    def test_incomplete_or_invalid_package_is_not_counted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_valid_contender(root, STUDIOS[0])
            (root / STUDIOS[0] / "src/main.js").write_text('fetch("https://example.invalid")', encoding="utf-8")
            self.assertEqual(completed_studios(root), [])
            self.assertEqual(next_studio(root), STUDIOS[0])

    def test_all_ten_valid_packages_report_round_one_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for studio in STUDIOS:
                make_valid_contender(root, studio)
            self.assertEqual(next_studio(root), "complete")
            status = render_status(root)
            self.assertIn("10/10", status)
            self.assertIn("does not claim those later phases are complete", status)


if __name__ == "__main__":
    unittest.main()
