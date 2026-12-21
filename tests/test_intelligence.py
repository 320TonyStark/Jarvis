import json
import unittest
from unittest.mock import patch

from intelligence.master_brain import MasterBrain, PlanningError
from intelligence.router import IntelligenceRouter


class Fake:
    def __init__(self, value="local result", error=None):
        self.value, self.error, self.calls = value, error, 0
    def generate(self, prompt):
        self.calls += 1
        if self.error:
            raise self.error
        return self.value


class IntelligenceTests(unittest.TestCase):
    def test_simple_task_stays_local(self):
        local, cloud = Fake(), Fake("cloud")
        router = IntelligenceRouter(local, cloud, 3)
        self.assertEqual(router.generate("Write a short project description"), "local result")
        self.assertEqual((local.calls, cloud.calls), (1, 0))
        self.assertEqual(router.last_route, "local")

    def test_advanced_task_routes_to_cloud(self):
        local, cloud = Fake(), Fake("cloud result")
        router = IntelligenceRouter(local, cloud, 1)
        self.assertEqual(router.generate("Design the architecture and integrate multiple files"), "cloud result")
        self.assertEqual((local.calls, cloud.calls), (0, 1))
        self.assertEqual(router.last_route, "cloud")

    def test_cloud_request_cap_is_enforced(self):
        local, cloud = Fake(), Fake("cloud result")
        router = IntelligenceRouter(local, cloud, 1)
        prompt = "Refactor architecture and debug cross-module integration"
        router.generate(prompt)
        router.generate(prompt)
        self.assertEqual(cloud.calls, 1)
        self.assertEqual(local.calls, 1)

    def test_cloud_failure_falls_back_to_local(self):
        local = Fake("safe local fallback")
        cloud = Fake(error=RuntimeError("offline"))
        router = IntelligenceRouter(local, cloud, 2, True)
        result = router.generate("Design architecture and integrate multiple files")
        self.assertEqual(result, "safe local fallback")
        self.assertEqual(router.last_route, "local-fallback")

    def test_cloud_failure_can_be_configured_to_stop(self):
        router = IntelligenceRouter(Fake(), Fake(error=RuntimeError("offline")), 2, False)
        with self.assertRaisesRegex(RuntimeError, "fallback is disabled"):
            router.generate("Design architecture and integrate multiple files")

    def test_master_brain_validates_plan_shape(self):
        plan = {"goal": "build", "steps": [{"id": "1", "objective": "code",
                "studio": "engineering", "acceptance_criteria": ["tests pass"],
                "dependencies": [], "risk": "low"}]}
        brain = MasterBrain(Fake(json.dumps(plan)))
        self.assertEqual(brain.plan("Build a small feature")["goal"], "build")

    def test_master_brain_rejects_incomplete_plan(self):
        brain = MasterBrain(Fake(json.dumps({"steps": [{"id": "1"}]})))
        with self.assertRaises(PlanningError):
            brain.plan("Build a feature")

    def test_master_brain_rejects_empty_goal(self):
        with self.assertRaises(PlanningError):
            MasterBrain(Fake()).plan("  ")


if __name__ == "__main__":
    unittest.main()
