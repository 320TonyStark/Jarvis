#!/usr/bin/env python3
"""Measure Jarvis startup, queue, memory-retrieval, and optional local-model performance."""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    import resource
except ImportError:  # pragma: no cover - Windows
    resource = None

from intelligence.memory import retrieve_project_memory
from orchestration.ai_worker import OllamaBackend
from orchestration.local_queue import LocalTaskQueue

ROOT = Path(__file__).resolve().parents[1]


def summarize(samples: list[float]) -> dict[str, float | int]:
    if not samples:
        raise ValueError("At least one timing sample is required")
    ordered = sorted(samples)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return {
        "samples": len(ordered),
        "min_seconds": round(ordered[0], 6),
        "median_seconds": round(statistics.median(ordered), 6),
        "p95_seconds": round(ordered[p95_index], 6),
        "max_seconds": round(ordered[-1], 6),
        "mean_seconds": round(statistics.mean(ordered), 6),
    }


def host_memory_info() -> dict[str, int] | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    values: dict[str, int] = {}
    for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
        key, _, remainder = line.partition(":")
        if key in {"MemTotal", "MemAvailable"}:
            parts = remainder.strip().split()
            if parts and parts[0].isdigit():
                values[key] = int(parts[0]) * 1024
    if "MemTotal" not in values:
        return None
    return {
        "total_mb": round(values["MemTotal"] / (1024 * 1024)),
        "available_mb": round(values.get("MemAvailable", 0) / (1024 * 1024)),
    }


def process_peak_rss_mb() -> float | None:
    if resource is None:
        return None
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports KiB; macOS reports bytes.
    divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
    return round(value / divisor, 2)


def ollama_process_stats() -> dict[str, tuple[int, float]]:
    proc = Path("/proc")
    if not proc.is_dir():
        return {}
    stats: dict[str, tuple[int, float]] = {}
    try:
        ticks_per_second = float(os.sysconf("SC_CLK_TCK"))
    except (OSError, ValueError, AttributeError):
        ticks_per_second = 100.0
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            command = (entry / "comm").read_text(encoding="utf-8").strip().lower()
            if "ollama" not in command:
                continue
            status = (entry / "status").read_text(encoding="utf-8", errors="replace")
            rss_kb = 0
            for line in status.splitlines():
                if line.startswith("VmRSS:"):
                    rss_kb = int(line.split()[1])
                    break
            stat_text = (entry / "stat").read_text(encoding="utf-8")
            fields = stat_text[stat_text.rfind(")") + 2:].split()
            cpu_seconds = (int(fields[11]) + int(fields[12])) / ticks_per_second
            stats[entry.name] = (rss_kb, cpu_seconds)
        except (OSError, ValueError, IndexError):
            continue
    return stats


def ollama_rss_mb() -> float | None:
    stats = ollama_process_stats()
    if not stats:
        return None
    return round(sum(value[0] for value in stats.values()) / 1024, 2)


def process_cpu_seconds() -> float:
    if resource is not None:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        return usage.ru_utime + usage.ru_stime
    return time.process_time()


class OllamaMemorySampler:
    def __init__(self, interval_seconds: float = 0.1):
        self.interval_seconds = interval_seconds
        self.peak_mb = 0.0
        self.cpu_seconds = 0.0
        self.last_cpu_by_pid: dict[str, float] = {}
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None

    def sample(self) -> None:
        stats = ollama_process_stats()
        if stats:
            current = sum(value[0] for value in stats.values()) / 1024
            self.peak_mb = max(self.peak_mb, current)
            for pid, (_rss_kb, cpu_seconds) in stats.items():
                previous = self.last_cpu_by_pid.get(pid, cpu_seconds)
                self.cpu_seconds += max(0.0, cpu_seconds - previous)
                self.last_cpu_by_pid[pid] = cpu_seconds

    def _run(self) -> None:
        while not self.stop_event.wait(self.interval_seconds):
            self.sample()

    def __enter__(self) -> "OllamaMemorySampler":
        self.sample()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=2)
        self.sample()


def validate_local_ollama_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Model benchmarking is restricted to local loopback Ollama URLs")


def benchmark_import_startup(samples: int) -> dict[str, float | int]:
    command = [
        sys.executable, "-c",
        "import orchestration.ai_worker; import intelligence.memory; import orchestration.local_queue",
    ]
    timings = []
    for _ in range(samples):
        started = time.perf_counter()
        result = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=30, check=False
        )
        timings.append(time.perf_counter() - started)
        if result.returncode:
            raise RuntimeError("Jarvis import startup failed: " + result.stderr[-1000:])
    return summarize(timings)


def benchmark_queue(tasks: int) -> dict[str, float | int]:
    timings = []
    with tempfile.TemporaryDirectory(prefix="jarvis-benchmark-") as temporary:
        queue = LocalTaskQueue(Path(temporary) / "queue.sqlite3")
        for index in range(tasks):
            started = time.perf_counter()
            task_id = queue.enqueue(f"Runtime benchmark task {index}", {"team_id": "qa"})
            claimed = queue.claim("benchmark-worker")
            if claimed is None or claimed["id"] != task_id:
                raise RuntimeError("Queue benchmark could not claim the task it enqueued")
            queue.finish(task_id, "benchmark-worker", {"benchmark": True})
            timings.append(time.perf_counter() - started)
    return summarize(timings)


def benchmark_memory_retrieval(samples: int) -> dict[str, Any]:
    query = "worker cancellation artifact publication MCP shared memory retrieval"
    timings = []
    result = ""
    for _ in range(samples):
        started = time.perf_counter()
        result = retrieve_project_memory(query, project_root=ROOT)
        timings.append(time.perf_counter() - started)
    sources = sorted({
        line.split(" — ", 1)[0].removeprefix("Source: ")
        for line in result.splitlines() if line.startswith("Source: ")
    })
    return {
        **summarize(timings),
        "context_chars": len(result),
        "sources": sources,
    }


def benchmark_model(model: str, ollama_url: str, timeout: int, keep_alive: str) -> dict[str, Any]:
    validate_local_ollama_url(ollama_url)
    backend = OllamaBackend(ollama_url, model, timeout=timeout, keep_alive=keep_alive)
    prompt = (
        'Return only a small JSON object with keys "summary" and "files". '
        'Use an empty files array and a one-sentence summary stating the local model is responsive.'
    )
    timings = []
    output_bytes = 0
    with OllamaMemorySampler() as sampler:
        for _ in range(2):
            started = time.perf_counter()
            output = backend.generate(prompt)
            timings.append(time.perf_counter() - started)
            if not isinstance(output, str) or not output.strip():
                raise RuntimeError("Ollama returned an empty response")
            output_bytes = len(output.encode("utf-8"))
    return {
        "model": model,
        "keep_alive": keep_alive,
        "cold_then_warm_seconds": [round(value, 3) for value in timings],
        "cold_seconds": round(timings[0], 3),
        "warm_seconds": round(timings[1], 3),
        "sampled_peak_ollama_rss_mb": round(sampler.peak_mb, 2) if sampler.peak_mb else None,
        "sampled_ollama_cpu_seconds": round(sampler.cpu_seconds, 3),
        "response_bytes": output_bytes,
    }


def run_benchmarks(
    samples: int = 5,
    queue_tasks: int = 50,
    include_model: bool = False,
    model: str = "qwen2.5:1.5b",
    ollama_url: str = "http://127.0.0.1:11434",
    timeout: int = 300,
    keep_alive: str = "1m",
) -> dict[str, Any]:
    if isinstance(samples, bool) or not 1 <= samples <= 20:
        raise ValueError("samples must be between 1 and 20")
    if isinstance(queue_tasks, bool) or not 1 <= queue_tasks <= 500:
        raise ValueError("queue_tasks must be between 1 and 500")
    cpu_before = process_cpu_seconds()
    report: dict[str, Any] = {
        "schema_version": 1,
        "host": {
            "platform": platform.platform(),
            "processor": platform.processor() or "unknown",
            "cpu_count": os.cpu_count(),
            "python": platform.python_version(),
            "memory": host_memory_info(),
        },
        "measurements": {
            "python_import_startup": benchmark_import_startup(samples),
            "sqlite_queue_roundtrip": benchmark_queue(queue_tasks),
            "shared_memory_retrieval": benchmark_memory_retrieval(samples * 4),
        },
        "python_process_peak_rss_mb": process_peak_rss_mb(),
        "note": (
            "These measurements describe the machine that ran this script. "
            "Run it on the target Chromebook for Chromebook evidence. "
            "The optional model test uses loopback Ollama only."
        ),
    }
    report["python_process_cpu_seconds"] = round(
        process_cpu_seconds() - cpu_before, 3
    )
    if include_model:
        if not 1 <= timeout <= 900:
            raise ValueError("timeout must be between 1 and 900 seconds")
        report["measurements"]["ollama_model"] = benchmark_model(
            model, ollama_url, timeout, keep_alive
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--queue-tasks", type=int, default=50)
    parser.add_argument("--include-model", action="store_true")
    parser.add_argument("--model", default="qwen2.5:1.5b")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--keep-alive", default="1m")
    args = parser.parse_args(argv)
    try:
        report = run_benchmarks(
            samples=args.samples,
            queue_tasks=args.queue_tasks,
            include_model=args.include_model,
            model=args.model,
            ollama_url=args.ollama_url,
            timeout=args.timeout,
            keep_alive=args.keep_alive,
        )
    except Exception as exc:
        print(json.dumps({
            "status": "failed",
            "error": f"{type(exc).__name__}: {str(exc)[:1000]}",
        }, sort_keys=True))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
