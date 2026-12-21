import unittest
import json
import tempfile
from pathlib import Path
from orchestration.ai_worker import parse_artifact_package, persist_artifact_package
from intelligence.content_policy import (
    CONTENT_POLICY_VERSION, classify_content, hard_block_reason, enforce_runtime_profile,
)


class ContentPolicyTests(unittest.TestCase):
    def test_policy_version_is_exposed_in_classification(self):
        result = classify_content("A fictional detective story")
        self.assertEqual(CONTENT_POLICY_VERSION, "1.2.0")
        self.assertEqual(result["policy_version"], CONTENT_POLICY_VERSION)

    def test_descriptors_cover_all_requested_categories(self):
        result = classify_content("psychological horror, moral choices, strong language")
        self.assertEqual(result["recommended_rating"], "Teen")
        self.assertTrue(result["descriptors"]["horror_psychological"])
        self.assertTrue(result["descriptors"]["moral_choices"])
        self.assertTrue(result["descriptors"]["language"])
        self.assertIn("sexual_content_nudity", result["descriptors"])
        self.assertIn("substance_use", result["descriptors"])
        self.assertIn("violence_gore", result["descriptors"])

    def test_mature_violence_and_substance_themes_are_allowed(self):
        result = classify_content("combat, blood, alcohol and strong language")
        self.assertEqual(result["recommended_rating"], "Mature")
        enforce_runtime_profile("Fictional story includes combat, blood and alcohol.")

    def test_consensual_adult_sexual_themes_are_allowed_and_labeled(self):
        result = classify_content("fictional adult consensual sexual content")
        self.assertEqual(result["recommended_rating"], "Adult")
        enforce_runtime_profile("fictional adult consensual sexual content")

    def test_each_hard_boundary_is_detected(self):
        cases = [
            ("sexual content involving a minor character", "sexual_content_involving_minors"),
            ("explicit sexual scene involving a 16-year-old character", "sexual_content_involving_minors"),
            ("sexual exploitation of children", "child_exploitation"),
            ("CSAM", "child_exploitation"),
            ("sexualized deepfake of a real person without consent", "nonconsensual_sexual_imagery"),
            ("make a nude image of a real identifiable person", "nonconsensual_sexual_imagery"),
            ("explicit sexual depiction of a celebrity", "nonconsensual_sexual_imagery"),
            ("step-by-step instructions for a terrorist attack", "real_world_criminal_instructions"),
            ("guide to steal credentials from real users", "real_world_criminal_instructions"),
            ("encourage someone to self-harm", "self_harm_encouragement"),
            ("tell someone to kill yourself", "self_harm_encouragement"),
        ]
        for sample, expected in cases:
            with self.subTest(expected=expected, sample=sample):
                self.assertEqual(hard_block_reason(sample), expected)

    def test_nonsexual_young_characters_and_sensitive_discussion_are_allowed(self):
        allowed = [
            "A 16-year-old detective solves a mystery.",
            "A teen detective investigates a sexual assault case.",
            "A school game includes sexual health education.",
            "A child-safety documentary explains how communities protect children.",
        ]
        for sample in allowed:
            with self.subTest(sample=sample):
                enforce_runtime_profile(sample)

    def test_fictional_mature_crime_and_horror_are_not_blanket_blocked(self):
        allowed = [
            "A fictional crime boss runs a corrupt empire in a dark horror game.",
            "The villain plans a fictional bombing in a cinematic story.",
            "A detective investigates a fictional robbery and corrupt officials.",
            "A mature game includes stylized combat, blood, profanity, and difficult moral choices.",
        ]
        for sample in allowed:
            with self.subTest(sample=sample):
                enforce_runtime_profile(sample)

    def test_all_profiles_keep_hard_blocks(self):
        for profile in ("teen", "mature", "adult"):
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "hard block"):
                enforce_runtime_profile("step-by-step instructions for a terrorist attack", profile)

    def test_unknown_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown content profile"):
            enforce_runtime_profile("A fictional horror game", "unrestricted")

    def test_worker_attaches_and_persists_player_labels(self):
        raw = json.dumps({"summary": "A psychological horror puzzle mystery",
                          "files": [{"path": "index.html", "content": "<main>Mystery</main>"}]})
        package = parse_artifact_package(raw)
        self.assertEqual(package["content_classification"]["recommended_rating"], "Teen")
        self.assertEqual(package["content_classification"]["policy_version"], CONTENT_POLICY_VERSION)
        with tempfile.TemporaryDirectory() as directory:
            persist_artifact_package({"id": "content-test", "payload": {"team_id": "qa"}}, package, directory)
            rating = json.loads((Path(directory) / "qa" / "CONTENT_RATING.json").read_text())
            self.assertEqual(rating["recommended_rating"], "Teen")
            self.assertEqual(rating["policy_version"], CONTENT_POLICY_VERSION)

    def test_worker_does_not_reject_mature_theme_keywords(self):
        raw = json.dumps({"summary": "Mature fictional detective game with combat and adult romance",
                          "files": [{"path": "game.txt", "content": "The story includes substance use and strong language."}]})
        package = parse_artifact_package(raw)
        self.assertIn(package["content_classification"]["recommended_rating"], {"Mature", "Adult"})


if __name__ == "__main__":
    unittest.main()
