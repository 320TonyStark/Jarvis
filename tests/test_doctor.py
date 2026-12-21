import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestration.doctor import (
    check_ollama, check_workspace, run_checks,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class DoctorTests(unittest.TestCase):
    @patch("orchestration.doctor.urlopen")
    def test_ollama_check_accepts_exact_installed_model(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({
            "models": [{"name": "qwen2.5-coder:1.5b"}]
        })
        result = check_ollama("http://127.0.0.1:11434", "qwen2.5-coder:1.5b")
        self.assertTrue(result["ok"])
        self.assertIn("installed", result["detail"])

    @patch("orchestration.doctor.urlopen")
    def test_ollama_check_reports_missing_model(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"models": [{"name": "tinyllama:latest"}]})
        result = check_ollama("http://localhost:11434", "qwen2.5-coder:1.5b")
        self.assertFalse(result["ok"])
        self.assertIn("not found", result["detail"])

    @patch("orchestration.doctor.urlopen", side_effect=OSError("connection refused"))
    def test_ollama_check_reports_unreachable_service(self, mocked_urlopen):
        result = check_ollama("http://127.0.0.1:11434", "qwen2.5-coder:1.5b")
        self.assertFalse(result["ok"])
        self.assertIn("Could not verify Ollama", result["detail"])

    def test_workspace_check_creates_directory_and_removes_probe(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / "new-workspace"
            result = check_workspace(workspace)
            self.assertTrue(result["ok"])
            self.assertTrue(workspace.is_dir())
            self.assertEqual(list(workspace.iterdir()), [])

    def test_offline_checks_do_not_contact_ollama(self):
        with tempfile.TemporaryDirectory() as temp:
            report = run_checks(workspace=Path(temp) / "workspace", skip_ollama=True)
        self.assertEqual(report["status"], "ready")
        self.assertEqual(
            [item["name"] for item in report["checks"]],
            ["python", "sqlite", "workspace"],
        )


if __name__ == "__main__":
    unittest.main()
