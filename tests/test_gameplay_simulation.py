import unittest

from scripts.gameplay_simulation import summarize_frame_times


class GameplaySimulationTests(unittest.TestCase):
    def test_summarizes_frame_time_diagnostics(self):
        result = summarize_frame_times([16.0, 16.5, 17.0, 18.0, 20.0])
        self.assertEqual(result["samples"], 5)
        self.assertGreater(result["average_fps"], 0)
        self.assertEqual(result["p99_frame_ms"], 18.0)

    def test_empty_samples_are_reported_as_unknown_zero_diagnostics(self):
        result = summarize_frame_times([])
        self.assertEqual(result["samples"], 0)
        self.assertEqual(result["average_fps"], 0.0)


if __name__ == "__main__":
    unittest.main()
