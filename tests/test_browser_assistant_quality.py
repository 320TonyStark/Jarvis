from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class BrowserAssistantQualityTests(unittest.TestCase):
    def test_browser_assistant_requests_complete_and_careful_code(self):
        source = (ROOT / "Jarvis.html").read_text(encoding="utf-8")
        for requirement in (
            "complete, self-contained solution",
            "consistent variable names and valid syntax",
            "expected input and boundary cases",
            "every required function and the program entry point",
            "do not use ellipses or placeholders",
            "instead of inventing missing code",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, source)

    def test_browser_assistant_has_a_larger_response_budget_and_lower_temperature(self):
        source = (ROOT / "Jarvis.html").read_text(encoding="utf-8")
        self.assertIn("temperature:0.35,max_tokens:1200,stream:false", source)
        self.assertNotIn("temperature:0.7,max_tokens:420,stream:false", source)


if __name__ == "__main__":
    unittest.main()
