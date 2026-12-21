import unittest

from scripts.benchmark_runtime import (
    benchmark_queue,
    summarize,
    validate_local_ollama_url,
)


class RuntimeBenchmarkTests(unittest.TestCase):
    def test_summarize_reports_median_and_p95(self):
        result = summarize([0.4, 0.1, 0.3, 0.2])
        self.assertEqual(result["samples"], 4)
        self.assertEqual(result["median_seconds"], 0.25)
        self.assertEqual(result["p95_seconds"], 0.4)

    def test_queue_benchmark_completes_each_task(self):
        result = benchmark_queue(3)
        self.assertEqual(result["samples"], 3)
        self.assertGreaterEqual(result["max_seconds"], result["min_seconds"])

    def test_full_offline_benchmark_smoke(self):
        from scripts.benchmark_runtime import run_benchmarks

        report = run_benchmarks(samples=1, queue_tasks=2)
        self.assertEqual(report["schema_version"], 1)
        self.assertIn("python_import_startup", report["measurements"])
        self.assertIn("sqlite_queue_roundtrip", report["measurements"])
        self.assertIn("shared_memory_retrieval", report["measurements"])
        self.assertNotIn("ollama_model", report["measurements"])
        self.assertEqual(report["measurements"]["sqlite_queue_roundtrip"]["samples"], 2)

    def test_model_benchmark_only_accepts_loopback_urls(self):
        validate_local_ollama_url("http://127.0.0.1:11434")
        validate_local_ollama_url("http://localhost:11434")
        with self.assertRaisesRegex(ValueError, "loopback"):
            validate_local_ollama_url("https://example.com")
        with self.assertRaisesRegex(ValueError, "loopback"):
            validate_local_ollama_url("http://192.168.1.10:11434")


if __name__ == "__main__":
    unittest.main()
