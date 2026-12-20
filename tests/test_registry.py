import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "agents/registry/agents.json").read_text(encoding="utf-8"))

    def test_has_500_unique_registered_identities(self):
        agents = self.data["agents"]
        self.assertEqual(len(agents), 500)
        self.assertEqual(len({a["id"] for a in agents}), 500)
        self.assertTrue(all(a["status"] == "registered" for a in agents))
        self.assertTrue(all(a["execution_state"] == "not_started" for a in agents))

    def test_ten_studios_with_fifty_each(self):
        counts = {}
        for agent in self.data["agents"]:
            counts[agent["studio"]] = counts.get(agent["studio"], 0) + 1
        self.assertEqual(len(counts), 10)
        self.assertEqual(set(counts.values()), {50})

if __name__ == "__main__":
    unittest.main()
