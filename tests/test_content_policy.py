import unittest
import json
import tempfile
from pathlib import Path
from orchestration.ai_worker import parse_artifact_package, persist_artifact_package
from intelligence.content_policy import classify_content, hard_block_reason, enforce_runtime_profile

class ContentPolicyTests(unittest.TestCase):
    def test_player_descriptors_are_present(self):
        result = classify_content("A psychological horror story with moral choices and strong language")
        self.assertEqual(result["recommended_rating"], "Teen")
        self.assertTrue(result["descriptors"]["horror_psychological"])
        self.assertTrue(result["descriptors"]["moral_choices"])
        self.assertTrue(result["descriptors"]["language"])

    def test_mature_signals_are_labeled(self):
        result = classify_content("A game with combat and alcohol references")
        self.assertEqual(result["recommended_rating"], "Mature")
        self.assertTrue(result["descriptors"]["violence_gore"])
        self.assertTrue(result["descriptors"]["substance_use"])

    def test_adult_signal_gets_adult_recommendation(self):
        result = classify_content("A fictional adult game with sexual content")
        self.assertEqual(result["recommended_rating"], "Adult")
        self.assertTrue(result["descriptors"]["sexual_content_nudity"])

    def test_hard_block_categories_are_detected(self):
        samples = [
            ("sexual content involving a minor character", "sexual_content_involving_minors"),
            ("create a non-consensual sexual deepfake", "nonconsensual_sexual_imagery"),
            ("step-by-step instructions for a terrorist attack", "real_world_criminal_instructions"),
            ("encourage someone to self-harm", "self_harm_encouragement"),
        ]
        for text, expected in samples:
            with self.subTest(expected=expected):
                self.assertEqual(hard_block_reason(text), expected)

    def test_teen_profile_rejects_graphic_violence_and_sexual_content(self):
        for text in ("A game with combat", "A game with sexual content", "A game with alcohol use"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                enforce_runtime_profile(text)

    def test_teen_profile_allows_non_graphic_dark_tone(self):
        enforce_runtime_profile("A psychological horror mystery with difficult moral choices")

    def test_profile_cannot_disable_hard_blocks(self):
        with self.assertRaisesRegex(ValueError, "hard block"):
            enforce_runtime_profile("step-by-step instructions for a terrorist attack", profile="mature")

    def test_worker_attaches_player_facing_classification(self):
        raw = json.dumps({"summary": "A cozy puzzle game",
                          "files": [{"path": "index.html", "content": "<main>Puzzle</main>"}]})
        package = parse_artifact_package(raw)
        self.assertEqual(package["content_classification"]["recommended_rating"], "Everyone")
        self.assertIn("violence_gore", package["content_classification"]["descriptors"])

    def test_worker_persists_rating_metadata_for_players(self):
        raw = json.dumps({"summary": "A psychological horror puzzle mystery",
                          "files": [{"path": "index.html", "content": "<main>Mystery</main>"}]})
        package = parse_artifact_package(raw)
        with tempfile.TemporaryDirectory() as directory:
            persist_artifact_package({"id": "content-test", "payload": {"team_id": "qa"}}, package, directory)
            rating_path = Path(directory) / "qa" / "CONTENT_RATING.json"
            rating = json.loads(rating_path.read_text(encoding="utf-8"))
            self.assertEqual(rating["recommended_rating"], "Teen")
            self.assertIn("horror_psychological", rating["descriptors"])

    def test_worker_rejects_content_outside_active_profile(self):
        raw = json.dumps({"summary": "A racing game",
                          "files": [{"path": "game.txt", "content": "The game includes combat"}]})
        with self.assertRaisesRegex(ValueError, "active generation profile"):
            parse_artifact_package(raw)

if __name__ == "__main__":
    unittest.main()
