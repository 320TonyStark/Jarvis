import json
import tempfile
import unittest
from unittest.mock import patch

from scripts.v1_2_acceptance import run_acceptance


class FakeBackend:
    model = "fake-v1.2"

    def generate(self, prompt):
        self.prompt = prompt
        return json.dumps({
            "summary": "Created a V1.2 acceptance smoke-test artifact.",
            "files": [{
                "path": "V1_2_SMOKE_TEST.md",
                "content": "# V1.2 Smoke Test\n\nThe local worker completed this acceptance artifact.",
            }],
        })


class V1_2AcceptanceTests(unittest.TestCase):
    def test_acceptance_checks_mcp_cancel_memory_and_policy_metadata(self):
        with patch("scripts.v1_2_acceptance.run_checks", return_value={"status": "ready", "checks": []}), \\
             patch("scripts.v1_2_acceptance.OllamaBackend", return_value=FakeBackend()):
            report = run_acceptance("fake-v1.2", "http://127.0.0.1:11434", 10)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["content_policy_version"], "1.2.0")
        self.assertTrue(report["cancelled_probe_task_id"])
        self.assertTrue(report["completed_task_id"])
        self.assertIn("MCP stdio submitted, cancelled, and retrieved tasks", report["verified_scope"])
        self.assertIn("Chromebook PWA installation and WebGPU acceptance", report["not_verified"])
        self.assertTrue(report["memory_sources"])

    def test_acceptance_stops_when_readiness_fails(self):
        with patch("scripts.v1_2_acceptance.run_checks", return_value={"status": "failed", "checks": ["model missing"]}):
            with self.assertRaisesRegex(RuntimeError, "Readiness checks failed"):
                run_acceptance("missing-model", "http://127.0.0.1:11434", 10)


if __name__ == "__main__":
    unittest.main()
