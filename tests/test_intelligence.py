import json
import os
import unittest
from unittest.mock import patch
from intelligence.master_brain import MasterBrain, PlanningError
from intelligence.router import IntelligenceRouter, build_router
from intelligence.providers import OllamaProvider

class Fake:
    def __init__(self, value="local result"):
        self.value, self.calls = value, 0
    def generate(self, prompt):
        self.calls += 1
        return self.value

class IntelligenceTests(unittest.TestCase):
    def test_all_tasks_use_local_provider_even_when_complex(self):
        local = Fake()
        router = IntelligenceRouter(local)
        self.assertEqual(router.generate("Design architecture and integrate multiple files"), "local result")
        self.assertEqual(local.calls, 1)
        self.assertEqual(router.last_route, "local")
        self.assertEqual(router.complexity("Design architecture and integrate multiple files"), "advanced")

    def test_free_only_router_ignores_cloud_credentials_and_settings(self):
        with patch.dict(os.environ, {"JARVIS_CLOUD_API_KEY": "must-not-be-used",
                                    "JARVIS_CLOUD_BASE_URL": "https://example.invalid",
                                    "JARVIS_CLOUD_MODEL": "paid-model"}):
            router = build_router("test-model", "http://127.0.0.1:11434", 10, "auto")
        self.assertIsInstance(router.local, OllamaProvider)
        self.assertFalse(hasattr(router, "cloud"))

    def test_paid_provider_modes_are_rejected(self):
        for mode in ("hybrid", "cloud"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "free-only"):
                build_router("test-model", "http://127.0.0.1:11434", 10, mode)

    def test_remote_model_endpoint_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "local Ollama URL"):
            build_router("test-model", "https://api.example.com", 10, "auto")

    def test_invalid_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            build_router("test-model", "http://127.0.0.1:11434", 10, "unknown")

    def test_master_brain_validates_plan_shape(self):
        plan = {"goal": "build", "steps": [{"id": "1", "objective": "code",
                "studio": "engineering", "acceptance_criteria": ["tests pass"],
                "dependencies": [], "risk": "low"}]}
        self.assertEqual(MasterBrain(Fake(json.dumps(plan))).plan("Build a small feature")["goal"], "build")

    def test_master_brain_rejects_incomplete_plan(self):
        with self.assertRaises(PlanningError):
            MasterBrain(Fake(json.dumps({"steps": [{"id": "1"}]}))).plan("Build a feature")

    def test_master_brain_rejects_empty_goal(self):
        with self.assertRaises(PlanningError):
            MasterBrain(Fake()).plan("  ")

if __name__ == "__main__":
    unittest.main()
