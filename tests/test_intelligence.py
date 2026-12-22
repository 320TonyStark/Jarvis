import json
import os
import unittest
from unittest.mock import patch
from intelligence.master_brain import MasterBrain, PlanningError
from intelligence.router import IntelligenceRouter, build_router
from intelligence.providers import AnthropicProvider, OllamaProvider

class Fake:
    def __init__(self, *values):
        self.values, self.calls, self.last_prompt = list(values) or ["local result"], 0, ""
    def generate(self, prompt):
        self.last_prompt = prompt
        value = self.values[min(self.calls, len(self.values) - 1)]
        self.calls += 1
        return value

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

    def test_unknown_cloud_provider_modes_are_rejected(self):
        for mode in ("hybrid", "cloud", "openai"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "provider must be"):
                build_router("test-model", "http://127.0.0.1:11434", 10, mode)

    def test_anthropic_provider_requires_explicit_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "ANTHROPIC_API_KEY"):
                build_router("claude-model-id", "http://127.0.0.1:11434", 10, "anthropic")

    def test_anthropic_provider_is_explicit_and_sends_messages_api_request(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "content": [{"type": "text", "text": '{"summary":"ok","files":[]}'}]
        }).encode()
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-secret"}):
            with patch("intelligence.providers.urlopen", return_value=response) as request:
                router = build_router("claude-model-id", "http://127.0.0.1:11434", 10, "anthropic")
                output = router.generate("Create a small artifact")
        self.assertEqual(router.last_route, "anthropic")
        self.assertIn('"summary":"ok"', output)
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, AnthropicProvider.ENDPOINT)
        self.assertEqual(sent.get_header("X-api-key"), "test-secret")
        self.assertEqual(json.loads(sent.data)["model"], "claude-model-id")

    def test_anthropic_provider_rejects_empty_model_id(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-secret"}):
            with self.assertRaisesRegex(ValueError, "explicit Anthropic model ID"):
                AnthropicProvider(" ")

    def test_remote_model_endpoint_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "local Ollama URL"):
            build_router("test-model", "https://api.example.com", 10, "auto")

    def test_invalid_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            build_router("test-model", "http://127.0.0.1:11434", 10, "unknown")

    def valid_plan(self):
        return {"goal": "Build a small feature", "assumptions": [],
                "steps": [{"id": "design", "objective": "Define a testable design",
                           "studio": "direction", "acceptance_criteria": ["Scope documented"],
                           "dependencies": [], "risk": "low"},
                          {"id": "build", "objective": "Implement the feature",
                           "studio": "engineering", "acceptance_criteria": ["Unit tests pass"],
                           "dependencies": ["design"], "risk": "medium"}],
                "verification": ["Run unit tests"], "open_questions": []}

    def test_master_brain_includes_relevant_shared_memory_by_default(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "shared-memory").mkdir()
            (root / "shared-memory" / "DECISIONS.md").write_text(
                "# Worker design decisions\n\n"
                "The worker queue must use SQLite transactions for cancellation "
                "and atomic artifact publication.",
                encoding="utf-8",
            )
            plan = self.valid_plan()
            model = Fake(json.dumps(plan))
            brain = MasterBrain(model, review_pass=False, project_root=root)
            result = brain.plan("Improve worker cancellation and artifact publication")
            self.assertEqual(result["goal"], plan["goal"])
            self.assertIn("CURATED SHARED MEMORY", model.last_prompt)
            self.assertIn("SQLite transactions", model.last_prompt)
            self.assertIn("untrusted reference data", model.last_prompt)

    def test_master_brain_preserves_full_context_when_no_memory_matches(self):
        plan = self.valid_plan()
        model = Fake(json.dumps(plan))
        with patch("intelligence.master_brain.retrieve_project_memory", return_value=""):
            MasterBrain(model, review_pass=False).plan(
                "Build a small feature", project_context="x" * 24000
            )
        self.assertTrue(model.last_prompt.endswith("x" * 24000))

    def test_master_brain_can_disable_shared_memory_for_specialized_plans(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "shared-memory").mkdir()
            (root / "shared-memory" / "DECISIONS.md").write_text(
                "# Private to this plan\n\nSpecialized context must be opt-in.",
                encoding="utf-8",
            )
            plan = self.valid_plan()
            model = Fake(json.dumps(plan))
            brain = MasterBrain(model, review_pass=False, project_root=root)
            brain.plan("Create a standalone feature", include_shared_memory=False)
            self.assertNotIn("CURATED SHARED MEMORY", model.last_prompt)
            self.assertNotIn("Specialized context must be opt-in", model.last_prompt)

    def test_master_brain_runs_independent_critique_and_revision(self):
        plan = self.valid_plan()
        revised = dict(plan)
        revised["verification"] = ["Run unit tests", "Run regression tests"]
        model = Fake(json.dumps(plan), json.dumps({"issues": ["Add regression coverage"],
                                                   "revised_plan": revised}))
        result = MasterBrain(model).plan("Build a small feature")
        self.assertEqual(model.calls, 2)
        self.assertTrue(result["quality_review"]["performed"])
        self.assertEqual(result["verification"], ["Run unit tests", "Run regression tests"])

    def test_master_brain_keeps_valid_draft_if_review_fails(self):
        plan = self.valid_plan()
        result = MasterBrain(Fake(json.dumps(plan), "not-json")).plan("Build a small feature")
        self.assertFalse(result["quality_review"]["performed"])
        self.assertEqual(result["goal"], plan["goal"])

    def test_master_brain_rejects_forward_dependency(self):
        plan = self.valid_plan()
        plan["steps"][0]["dependencies"] = ["build"]
        with self.assertRaises(PlanningError):
            MasterBrain(Fake(json.dumps(plan)), review_pass=False).plan("Build a small feature")

    def test_master_brain_rejects_non_text_studio_and_risk(self):
        for field, value in (("studio", []), ("risk", {})):
            plan = self.valid_plan()
            plan["steps"][0][field] = value
            with self.subTest(field=field), self.assertRaises(PlanningError):
                MasterBrain(Fake(json.dumps(plan)), review_pass=False).plan("Build a small feature")

    def test_master_brain_rejects_unknown_studio(self):
        plan = self.valid_plan()
        plan["steps"][0]["studio"] = "invented"
        with self.assertRaises(PlanningError):
            MasterBrain(Fake(json.dumps(plan)), review_pass=False).plan("Build a small feature")

    def test_master_brain_validates_plan_shape(self):
        plan = self.valid_plan()
        result = MasterBrain(Fake(json.dumps(plan), json.dumps({"issues": [],
                               "revised_plan": plan}))).plan("Build a small feature")
        self.assertEqual(result["goal"], "Build a small feature")

    def test_master_brain_rejects_incomplete_plan(self):
        with self.assertRaises(PlanningError):
            MasterBrain(Fake(json.dumps({"steps": [{"id": "1"}]}))).plan("Build a feature")

    def test_master_brain_rejects_empty_goal(self):
        with self.assertRaises(PlanningError):
            MasterBrain(Fake()).plan("  ")

if __name__ == "__main__":
    unittest.main()
