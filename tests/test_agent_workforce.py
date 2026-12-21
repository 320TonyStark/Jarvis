import json
import tempfile
import unittest
from pathlib import Path

from orchestration.agent_workforce import (
    DEFAULT_REGISTRY, activity_snapshot, enqueue_lead_synthesis,
    enqueue_peer_reviews, enqueue_specialist_tasks, load_registry,
    studio_roster, write_activity_snapshot,
)
from orchestration.local_queue import LocalTaskQueue


class AgentWorkforceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.queue = LocalTaskQueue(self.root / "queue.sqlite3")
        self.registry = load_registry(DEFAULT_REGISTRY)

    def tearDown(self):
        self.temp.cleanup()

    def test_activates_four_specialists_and_one_lead_as_separate_tasks(self):
        lead, specialists = studio_roster(self.registry, "art")
        self.assertEqual(len(specialists), 4)
        self.assertEqual(lead["tier"], "lead")
        task_ids = enqueue_specialist_tasks(self.queue, self.registry, "art")
        self.assertEqual(len(task_ids), 4)
        tasks = self.queue.list_tasks()
        self.assertEqual({t["payload"]["agent_id"] for t in tasks},
                         {a["id"] for a in specialists})
        self.assertTrue(all(t["payload"]["required_deliverables"][0].startswith("collaboration/")
                            for t in tasks))

    def test_lead_cannot_synthesize_until_all_specialist_outputs_exist(self):
        _, specialists = studio_roster(self.registry, "art")
        with self.assertRaisesRegex(ValueError, "missing specialist contribution"):
            enqueue_lead_synthesis(self.queue, self.registry, "art", self.root)
        for agent in specialists:
            path = self.root / "art" / "collaboration" / f"{agent['id']}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"Contribution by {agent['id']}", encoding="utf-8")
        task_id = enqueue_lead_synthesis(self.queue, self.registry, "art", self.root)
        task = next(t for t in self.queue.list_tasks() if t["id"] == task_id)
        self.assertEqual(task["payload"]["workforce_phase"], "lead_synthesis")
        self.assertIn("Contribution by", task["payload"]["brief"])

    def test_peer_reviews_form_a_ring_between_all_ten_studios(self):
        for studio in ("direction", "engineering", "worldbuilding", "art", "gameplay",
                       "ai", "audio", "economy", "qa", "performance"):
            folder = self.root / studio
            folder.mkdir(parents=True)
            (folder / "CONCEPT.md").write_text(f"{studio} concept", encoding="utf-8")
        ids = enqueue_peer_reviews(self.queue, self.registry, self.root)
        self.assertEqual(len(ids), 10)
        tasks = self.queue.list_tasks()
        self.assertEqual(len(tasks), 10)
        pairs = {(t["payload"]["reviewer_studio"], t["payload"]["target_studio"]) for t in tasks}
        self.assertEqual(len(pairs), 10)
        self.assertIn(("art", "gameplay"), pairs)
        self.assertIn(("performance", "direction"), pairs)

    def test_activity_snapshot_distinguishes_waiting_and_finished_helpers(self):
        task_id = self.queue.enqueue("Specialist work", {
            "agent_id": "agent-001", "agent_role": "systems designer",
            "team_id": "art", "workforce_phase": "specialist_contribution",
        })
        self.assertEqual(activity_snapshot(self.queue)["waiting_count"], 1)
        claimed = self.queue.claim("worker")
        self.assertEqual(claimed["id"], task_id)
        snapshot = activity_snapshot(self.queue)
        self.assertEqual(snapshot["active_count"], 1)
        self.queue.finish(task_id, "worker", {"ok": True})
        snapshot = activity_snapshot(self.queue)
        self.assertEqual(snapshot["finished_count"], 1)
        self.assertEqual(snapshot["agents"][0]["state"], "finished")

    def test_activity_snapshot_is_written_as_machine_readable_file(self):
        self.queue.enqueue("Specialist work", {"agent_id": "agent-002"})
        target = self.root / "WORKFORCE_STATUS.json"
        write_activity_snapshot(self.queue, target, "agent-002")
        data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(data["currently_processing_agent"], "agent-002")
        self.assertEqual(data["waiting_count"], 1)


if __name__ == "__main__":
    unittest.main()
