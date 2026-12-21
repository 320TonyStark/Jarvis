import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from orchestration.local_queue import LocalTaskQueue
from scripts.run_production_pipeline import STUDIOS, run_pipeline


class FakePipelineBackend:
    model = "deterministic-test-model"

    def __init__(self, workspace):
        self.workspace = Path(workspace)

    def generate(self, prompt):
        task_data = json.loads(prompt.split("TASK DATA (JSON):", 1)[1])
        payload = task_data["payload"]
        studio = payload.get("team_id", "unknown")
        files = []
        for relative in payload.get("required_deliverables", []):
            if relative == "judging/AI_SCORE.json":
                categories = (
                    "originality_identity", "fun_engagement", "depth_agency",
                    "world_level_design", "art_presentation", "accessibility_usability",
                    "stability_correctness", "performance_scalability", "replayability",
                )
                value = {
                    "studio": studio,
                    "scores": {
                        key: {"score": 6, "evidence": "unknown",
                              "justification": "Evidence is limited to this deterministic integration test."}
                        for key in categories
                    },
                    "strengths": ["Clear test fixture"],
                    "risks": ["Not a human playtest"],
                    "recommendation": "Continue with real-model and human verification.",
                }
                output = json.dumps(value)
            elif relative == "PEER_REVIEW.md":
                output = "REVIEW STATUS: COMPLETED\nReviewer: deterministic test\nThree actionable findings."
            elif relative == "TEAM_DECISION.md":
                output = "Studio decision: accept the strongest evidence-backed suggestions."
            elif relative == "REVISION_LOG.md":
                output = "Review findings were considered; deferred work is recorded."
            elif relative.startswith("collaboration/"):
                output = "Specialist contribution: concrete recommendations and measurable checks."
            else:
                source = self.workspace / studio / relative
                output = source.read_text(encoding="utf-8") if source.is_file() else "Test artifact."
            files.append({"path": relative, "content": output})
        return json.dumps({"summary": "Deterministic integration output.", "files": files})

    def close(self):
        return None


class ProductionPipelineIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workspace = self.root / "contenders"
        self.workspace.mkdir()
        self.database = self.root / "production.sqlite3"
        for studio in STUDIOS:
            folder = self.workspace / studio
            (folder / "src").mkdir(parents=True)
            (folder / "CONCEPT.md").write_text(f"{studio} concept", encoding="utf-8")
            (folder / "DESIGN.md").write_text("A small playable prototype design.", encoding="utf-8")
            (folder / "index.html").write_text("<main>Test prototype</main>", encoding="utf-8")
            (folder / "src" / "main.js").write_text("console.log('test');", encoding="utf-8")
            (folder / "src" / "style.css").write_text("body { margin: 0; }", encoding="utf-8")
            (folder / "README.md").write_text("Run the test prototype.", encoding="utf-8")
            (folder / "TEST_PLAN.md").write_text("Check that the prototype loads.", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_all_ten_studios_complete_80_task_pipeline_with_fake_model(self):
        backend_factory = lambda *args, **kwargs: FakePipelineBackend(self.workspace)
        from scripts import run_studio_team, run_peer_reviews, run_revision_round, final_judging

        def command_runner(command, **kwargs):
            module = command[2]
            args = command[3:]
            values = {}
            index = 0
            while index < len(args):
                if args[index].startswith("--") and index + 1 < len(args):
                    values[args[index]] = args[index + 1]
                    index += 2
                else:
                    index += 1
            common = (
                values["--db"], values["--workspace"], values["--ollama-url"],
                values["--model"], int(values["--timeout"]),
            )
            if module == "scripts.run_studio_team":
                run_studio_team.run_studio(values["--studio"], *common)
            elif module == "scripts.run_peer_reviews":
                run_peer_reviews.run_reviews(*common)
            elif module == "scripts.run_revision_round":
                run_revision_round.run_revision_round(
                    *common, max_attempts=int(values["--max-attempts"])
                )
            elif module == "scripts.final_judging":
                final_judging.run_final_judging(
                    *common, max_attempts=int(values["--max-attempts"])
                )
            else:
                raise AssertionError(f"Unexpected pipeline command: {module}")
            return SimpleNamespace(returncode=0, stdout="completed", stderr="")

        with (
            patch.object(run_studio_team, "OllamaBackend", side_effect=backend_factory),
            patch.object(run_peer_reviews, "OllamaBackend", side_effect=backend_factory),
            patch.object(run_revision_round, "OllamaBackend", side_effect=backend_factory),
            patch.object(final_judging, "OllamaBackend", side_effect=backend_factory),
            patch("scripts.run_revision_round.validate_contender", return_value=None),
            patch("scripts.run_revision_round.subprocess.run",
                  return_value=SimpleNamespace(returncode=0, stderr="")),
            patch("scripts.run_revision_round.run_browser_check",
                  return_value=(True, "Browser smoke check passed in deterministic test.")),
            patch("scripts.run_revision_round.run_simulation",
                  return_value=(True, "Input simulation passed in deterministic test.")),
        ):
            report = run_pipeline(
                str(self.database), str(self.workspace),
                command_runner=command_runner,
                validator=lambda studio, root: None,
                stage_timeout=300,
            )

        self.assertEqual(report["status"], "completed")
        self.assertEqual(len(report["stages"]), 14)
        queue = LocalTaskQueue(self.database)
        tasks = queue.list_tasks()
        self.assertEqual(len(tasks), 80)
        self.assertTrue(all(task["status"] == "completed" for task in tasks))
        for studio in STUDIOS:
            folder = self.workspace / studio
            self.assertTrue((folder / "TEAM_DECISION.md").is_file())
            self.assertTrue((folder / "PEER_REVIEW.md").is_file())
            self.assertTrue((folder / "REVISION_LOG.md").is_file())
            self.assertTrue((folder / "PLAYTEST_REPORT.md").is_file())
            self.assertTrue((folder / "SIMULATION_REPORT.md").is_file())
            self.assertTrue((folder / "FINAL_SCORECARD.md").is_file())
        self.assertEqual(report["acceptance"]["human_playtesting"], "not_performed")
        self.assertEqual(report["acceptance"]["target_hardware_performance"], "not_certified")


if __name__ == "__main__":
    unittest.main()
