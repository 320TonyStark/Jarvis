import tempfile
import unittest
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from orchestration.swarm_coordinator import DEFAULT_REGISTRY, seed_competition, summarize


class SwarmCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.queue = LocalTaskQueue(Path(self.temp_dir.name) / "swarm.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_seeds_ten_independent_studio_tasks(self):
        scheduled = seed_competition(self.queue, DEFAULT_REGISTRY)
        self.assertEqual(len(scheduled), 10)
        tasks = self.queue.list_tasks()
        self.assertEqual(len(tasks), 10)
        studios = {task["payload"]["team_id"] for task in tasks}
        self.assertEqual(len(studios), 10)
        for task in tasks:
            payload = task["payload"]
            self.assertEqual(payload["registered_team_size"], 50)
            self.assertEqual(len(payload["registered_team_identity_ids"]), 50)
            self.assertEqual(payload["phase"], "independent_first_round")
            self.assertIn("not 50 running processes", payload["execution_note"])
            self.assertEqual(task["status"], "queued")

    def test_seeding_is_idempotent(self):
        first = seed_competition(self.queue, DEFAULT_REGISTRY)
        second = seed_competition(self.queue, DEFAULT_REGISTRY)
        self.assertEqual(
            {item["studio"]: item["task_id"] for item in first},
            {item["studio"]: item["task_id"] for item in second},
        )
        self.assertEqual(len(self.queue.list_tasks()), 10)

    def test_status_reports_studio_progress_without_claiming_execution(self):
        seed_competition(self.queue, DEFAULT_REGISTRY)
        status = summarize(self.queue)
        self.assertEqual(status["total_tasks"], 10)
        self.assertEqual(status["by_status"], {"queued": 10})
        self.assertEqual(len(status["game_jam_studios"]), 10)


if __name__ == "__main__":
    unittest.main()
