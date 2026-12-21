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
from scripts.run_studio_team import run_studio
from scripts.run_peer_reviews import run_reviews
from unittest.mock import patch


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
        folder = self.root / "art"
        folder.mkdir(parents=True)
        (folder / "CONCEPT.md").write_text("A fresh game concept.", encoding="utf-8")
        task_ids = enqueue_specialist_tasks(self.queue, self.registry, "art", self.root)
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

    def test_specialist_intake_rejects_symlinked_contender_evidence(self):
        folder = self.root / "art"
        folder.mkdir(parents=True)
        outside = self.root / "private-not-for-model.txt"
        outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
        (folder / "CONCEPT.md").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            enqueue_specialist_tasks(self.queue, self.registry, "art", self.root)

    def test_lead_synthesis_rejects_symlinked_specialist_contribution(self):
        _, specialists = studio_roster(self.registry, "art")
        folder = self.root / "art" / "collaboration"
        folder.mkdir(parents=True)
        outside = self.root / "private-not-for-model.txt"
        outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
        for agent in specialists[1:]:
            (folder / f"{agent['id']}.md").write_text("Safe contribution", encoding="utf-8")
        (folder / f"{specialists[0]['id']}.md").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            enqueue_lead_synthesis(self.queue, self.registry, "art", self.root)

    def test_peer_review_intake_rejects_symlinked_target_evidence(self):
        for studio in ("direction", "engineering"):
            (self.root / studio).mkdir(parents=True)
        outside = self.root / "private-not-for-model.txt"
        outside.write_text("PRIVATE MATERIAL", encoding="utf-8")
        (self.root / "engineering" / "CONCEPT.md").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            enqueue_peer_reviews(self.queue, self.registry, self.root)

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

    def test_full_studio_workforce_runs_four_specialists_then_lead(self):
        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                task_data = json.loads(prompt.split("TASK DATA (JSON):", 1)[1])
                paths = task_data["payload"]["required_deliverables"]
                files = []
                for path in paths:
                    text = "REVIEW STATUS: COMPLETED\\n" if path == "PEER_REVIEW.md" else "Concrete specialist output."
                    files.append({"path": path, "content": text})
                return json.dumps({"summary": "Completed assigned specialist work.", "files": files})

        db = str(self.root / "studio.sqlite3")
        workspace_path = self.root / "contenders"
        art_folder = workspace_path / "art"
        art_folder.mkdir(parents=True)
        (art_folder / "CONCEPT.md").write_text("Independent concept.", encoding="utf-8")
        (art_folder / "DESIGN.md").write_text("Playable design.", encoding="utf-8")
        workspace = str(workspace_path)
        with patch("scripts.run_studio_team.OllamaBackend", return_value=FakeBackend()):
            self.assertEqual(run_studio("art", db, workspace, "http://local", "fake", 10), 0)
        folder = self.root / "contenders" / "art"
        self.assertTrue((folder / "TEAM_DECISION.md").is_file())
        self.assertEqual(len(list((folder / "collaboration").glob("agent-*.md"))), 4)
        status = json.loads((folder / "WORKFORCE_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual(status["finished_count"], 5)
        self.assertEqual(status["waiting_count"], 0)

    def test_full_peer_review_round_runs_ten_independent_reviews(self):
        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                task_data = json.loads(prompt.split("TASK DATA (JSON):", 1)[1])
                paths = task_data["payload"]["required_deliverables"]
                return json.dumps({
                    "summary": "Completed independent file review.",
                    "files": [{"path": path,
                               "content": "REVIEW STATUS: COMPLETED\\nReviewer: "
                                          + task_data["payload"]["agent_id"]
                                          + "\\nThree evidence-based improvements."}
                              for path in paths],
                })

        workspace = self.root / "contenders"
        for studio in ("direction", "engineering", "worldbuilding", "art", "gameplay",
                       "ai", "audio", "economy", "qa", "performance"):
            folder = workspace / studio
            folder.mkdir(parents=True)
            (folder / "CONCEPT.md").write_text(f"{studio} concept", encoding="utf-8")
        with patch("scripts.run_peer_reviews.OllamaBackend", return_value=FakeBackend()):
            self.assertEqual(run_reviews(str(self.root / "reviews.sqlite3"), str(workspace),
                                         "http://local", "fake", 10), 0)
        for studio in ("direction", "engineering", "worldbuilding", "art", "gameplay",
                       "ai", "audio", "economy", "qa", "performance"):
            review = (workspace / studio / "PEER_REVIEW.md").read_text(encoding="utf-8")
            self.assertIn("REVIEW STATUS: COMPLETED", review)
        activity = json.loads((workspace / "workforce" / "PEER_REVIEW_ACTIVITY.json").read_text())
        self.assertEqual(activity["finished_count"], 10)
        self.assertTrue(all(item["reviewing_studio"] for item in activity["agents"]))
        self.assertTrue(all(item["target_studio"] for item in activity["agents"]))

    def test_activity_snapshot_rejects_symlinked_workspace_directory(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "workforce").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic-link"):
            write_activity_snapshot(
                self.queue, self.root / "workforce" / "status.json",
                workspace_root=self.root,
            )

    def test_activity_snapshot_is_written_as_machine_readable_file(self):
        self.queue.enqueue("Specialist work", {"agent_id": "agent-002"})
        target = self.root / "WORKFORCE_STATUS.json"
        write_activity_snapshot(self.queue, target, "agent-002")
        data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(data["currently_processing_agent"], "agent-002")
        self.assertEqual(data["waiting_count"], 1)


if __name__ == "__main__":
    unittest.main()
