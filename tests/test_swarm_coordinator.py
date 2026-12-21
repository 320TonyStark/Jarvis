import tempfile
import unittest
from pathlib import Path

from orchestration.local_queue import LocalTaskQueue
from orchestration.swarm_coordinator import DEFAULT_REGISTRY, seed_competition, summarize
from scripts.validate_contender import REQUIRED, validate_contender

PLAYABLE_INPUT_SOURCE = "const player = { x: 0 }; window.addEventListener('keydown', (event) => { if (event.key === 'ArrowRight') player.x += 1; });"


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

    def test_repair_feedback_is_attached_to_requeued_studio_task(self):
        scheduled = seed_competition(
            self.queue, DEFAULT_REGISTRY, selected_studio="art",
            repair_feedback="Validator: missing src/main.js",
        )
        self.assertEqual(len(scheduled), 1)
        task = self.queue.list_tasks()[0]
        self.assertIn("missing src/main.js", task["payload"]["repair_feedback"])

    def test_seeding_is_idempotent(self):
        first = seed_competition(self.queue, DEFAULT_REGISTRY)
        second = seed_competition(self.queue, DEFAULT_REGISTRY)
        self.assertEqual(
            {item["studio"]: item["task_id"] for item in first},
            {item["studio"]: item["task_id"] for item in second},
        )
        self.assertEqual(len(self.queue.list_tasks()), 10)

    def test_static_contender_validator_accepts_complete_offline_package(self):
        root = Path(self.temp_dir.name) / "contenders"
        folder = root / "art"
        for relative in REQUIRED:
            path = folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative == "index.html":
                content = '<html><head><link rel="stylesheet" href="src/style.css"></head><body><script src="src/main.js"></script></body></html>'
            elif relative == "src/main.js":
                content = PLAYABLE_INPUT_SOURCE
            else:
                content = "# " + relative + "\nComplete first-round deliverable.\n"
            path.write_text(content, encoding="utf-8")
        self.assertEqual(len(validate_contender("art", root)), 10)

    def test_static_contender_validator_rejects_remote_runtime_calls(self):
        root = Path(self.temp_dir.name) / "contenders"
        folder = root / "qa"
        for relative in REQUIRED:
            path = folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative == "index.html":
                content = '<link href="src/style.css"><script src="src/main.js"></script>'
            elif relative == "src/main.js":
                content = PLAYABLE_INPUT_SOURCE + ' fetch("https://example.invalid/api");'
            else:
                content = "Complete record"
            path.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "External network"):
            validate_contender("qa", root)

    def test_static_contender_validator_rejects_placeholder_gameplay(self):
        root = Path(self.temp_dir.name) / "contenders"
        folder = root / "direction"
        for relative in REQUIRED:
            path = folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative == "index.html":
                content = '<link href="src/style.css"><script src="src/main.js"></script>'
            elif relative == "src/main.js":
                content = "const handleInput = (event) => { // Handle player input }; const checkCollision = () => { // Check for collisions };"
            else:
                content = "Complete record"
            path.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unimplemented placeholder gameplay"):
            validate_contender("direction", root)

    def test_static_contender_validator_rejects_empty_handlers(self):
        root = Path(self.temp_dir.name) / "contenders"
        folder = root / "audio"
        for relative in REQUIRED:
            path = folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative == "index.html":
                content = '<link href="src/style.css"><script src="src/main.js"></script>'
            elif relative == "src/main.js":
                content = "window.addEventListener('click', () => {});"
            else:
                content = "Complete record"
            path.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "empty function"):
            validate_contender("audio", root)

    def test_status_reports_studio_progress_without_claiming_execution(self):
        seed_competition(self.queue, DEFAULT_REGISTRY)
        status = summarize(self.queue)
        self.assertEqual(status["total_tasks"], 10)
        self.assertEqual(status["by_status"], {"queued": 10})
        self.assertEqual(len(status["game_jam_studios"]), 10)


if __name__ == "__main__":
    unittest.main()
