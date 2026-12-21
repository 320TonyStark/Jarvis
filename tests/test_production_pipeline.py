import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from orchestration.local_queue import LocalTaskQueue
from scripts.run_production_pipeline import DEFAULT_REPORT, STUDIOS, run_pipeline


class ProductionPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workspace = self.root / "contenders"
        self.workspace.mkdir()
        self.database = self.root / "pipeline.sqlite3"

    def tearDown(self):
        self.temp.cleanup()

    def test_pipeline_runs_all_gated_stages_and_writes_measured_report(self):
        commands = []

        def runner(command, **kwargs):
            commands.append(command)
            return SimpleNamespace(returncode=0, stdout="stage ok", stderr="")

        report = run_pipeline(
            str(self.database), str(self.workspace),
            command_runner=runner, validator=lambda studio, root: True,
            clock=iter(range(1000)).__next__,
        )
        self.assertEqual(report["status"], "completed")
        self.assertEqual(len(report["stages"]), 14)
        self.assertEqual(len(commands), 13)
        self.assertEqual(
            [stage["name"] for stage in report["stages"][1:11]],
            [f"studio_workforce_{studio}" for studio in STUDIOS],
        )
        self.assertEqual(report["stages"][-3]["name"], "cross_studio_peer_review")
        self.assertEqual(report["stages"][-2]["name"], "evidence_based_revision_and_qa")
        self.assertEqual(report["stages"][-1]["name"], "evidence_labelled_final_judging")
        self.assertEqual(report["acceptance"]["human_playtesting"], "not_performed")
        saved = json.loads((self.workspace / DEFAULT_REPORT).read_text(encoding="utf-8"))
        self.assertEqual(saved["status"], "completed")

    def test_failed_stage_stops_pipeline_and_records_failure(self):
        commands = []

        def runner(command, **kwargs):
            commands.append(command)
            return SimpleNamespace(returncode=2, stdout="", stderr="fake failure")

        with self.assertRaisesRegex(RuntimeError, "studio_workforce_direction"):
            run_pipeline(
                str(self.database), str(self.workspace),
                command_runner=runner, validator=lambda studio, root: None,
            )
        self.assertEqual(len(commands), 1)
        saved = json.loads((self.workspace / DEFAULT_REPORT).read_text(encoding="utf-8"))
        self.assertEqual(saved["status"], "failed")
        self.assertEqual(saved["stages"][-1]["status"], "failed")
        self.assertNotIn("cross_studio_peer_review", [item["name"] for item in saved["stages"]])

    def test_static_preflight_failure_is_recorded_and_stops_pipeline(self):
        def invalid_package(studio, root):
            raise ValueError("missing required artifact")

        with self.assertRaisesRegex(ValueError, "missing required artifact"):
            run_pipeline(
                str(self.database), str(self.workspace),
                command_runner=lambda *a, **k: self.fail("no stage may run"),
                validator=invalid_package,
            )
        saved = json.loads((self.workspace / DEFAULT_REPORT).read_text(encoding="utf-8"))
        self.assertEqual(saved["stages"][0]["name"], "static_package_preflight")
        self.assertEqual(saved["stages"][0]["status"], "failed")

    def test_requires_fresh_queue_database(self):
        queue = LocalTaskQueue(self.database)
        queue.enqueue("old task", {})
        with self.assertRaisesRegex(ValueError, "fresh, empty"):
            run_pipeline(
                str(self.database), str(self.workspace),
                command_runner=lambda *a, **k: None,
                validator=lambda studio, root: None,
            )

    def test_rejects_invalid_limits_before_creating_pipeline(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            run_pipeline(
                str(self.database), str(self.workspace), stage_timeout=0,
                command_runner=lambda *a, **k: None,
                validator=lambda studio, root: None,
            )


if __name__ == "__main__":
    unittest.main()
