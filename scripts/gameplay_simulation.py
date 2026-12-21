#!/usr/bin/env python3
"""Run a repeatable browser-input soak and record runtime diagnostics.

This is an automated interaction smoke simulation, not a human playtest or a
reference-hardware performance benchmark. Headless CI frame timings are only
diagnostic and must never be presented as a 60 FPS certification.
"""
from __future__ import annotations

import argparse
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import mean
from typing import Any


def summarize_frame_times(samples: list[float]) -> dict[str, float | int]:
    values = sorted(value for value in samples if isinstance(value, (int, float)) and value > 0)
    if not values:
        return {"samples": 0, "average_fps": 0.0, "p95_frame_ms": 0.0, "p99_frame_ms": 0.0}
    def percentile(p: float) -> float:
        index = min(len(values) - 1, max(0, int((len(values) - 1) * p)))
        return float(values[index])
    avg_ms = mean(values)
    return {
        "samples": len(values),
        "average_fps": round(1000.0 / avg_ms, 2),
        "p95_frame_ms": round(percentile(0.95), 2),
        "p99_frame_ms": round(percentile(0.99), 2),
    }


def run_simulation(studio: str, root: str | Path = "game/contenders",
                   screenshot_root: str | Path = "artifacts/gameplay-simulations",
                   duration_seconds: int = 8) -> tuple[bool, str]:
    if not 1 <= duration_seconds <= 30:
        raise ValueError("duration_seconds must be between 1 and 30")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright and Chromium before running simulation") from exc

    folder = (Path(root) / studio).resolve()
    if not (folder / "index.html").is_file():
        raise FileNotFoundError(f"Missing game entry page for {studio}")
    screenshots = Path(screenshot_root)
    screenshots.mkdir(parents=True, exist_ok=True)
    screenshot = screenshots / f"{studio}-simulation.png"
    errors: list[str] = []
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        partial(SimpleHTTPRequestHandler, directory=str(folder)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    browser = None
    title = ""
    inputs = 0
    metrics: dict[str, Any] = {}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda error: errors.append("Page error: " + str(error)[:300]))
            page.on("console", lambda message: errors.append("Console error: " + message.text[:300])
                     if message.type == "error" else None)
            page.add_init_script("""(() => {
                window.__jarvisInputCount = 0;
                for (const type of ['keydown','keyup','pointerdown','pointerup','click']) {
                    window.addEventListener(type, () => window.__jarvisInputCount++, true);
                }
            })();""")
            response = page.goto(
                f"http://127.0.0.1:{server.server_port}/index.html",
                wait_until="networkidle", timeout=30000,
            )
            if response is None or not response.ok:
                raise RuntimeError("Game entry page did not load successfully")
            title = page.title().strip()
            page.evaluate("""() => {
                window.__jarvisFrameTimes = [];
                let previous = performance.now();
                const sample = now => {
                    window.__jarvisFrameTimes.push(now - previous);
                    previous = now;
                    requestAnimationFrame(sample);
                };
                requestAnimationFrame(sample);
            }""")
            # Repeat a small, deterministic set of common inputs.
            for key in ("ArrowUp", "ArrowRight", "Space", "ArrowLeft", "ArrowDown"):
                page.keyboard.down(key)
                page.wait_for_timeout(120)
                page.keyboard.up(key)
                page.wait_for_timeout(80)
            buttons = page.locator("button:visible")
            if buttons.count():
                try:
                    buttons.first.click(timeout=1500)
                except Exception as exc:
                    errors.append("Visible button interaction failed: " + str(exc)[:200])
            page.wait_for_timeout(duration_seconds * 1000)
            metrics = page.evaluate("""() => {
                const samples = window.__jarvisFrameTimes || [];
                const sorted = samples.filter(Number.isFinite).filter(v => v > 0).sort((a,b) => a-b);
                const percentile = p => sorted.length ? sorted[Math.min(sorted.length-1, Math.floor((sorted.length-1)*p))] : 0;
                const average = sorted.length ? sorted.reduce((a,b) => a+b,0)/sorted.length : 0;
                return {
                    frames: sorted.length,
                    average_fps: average ? Math.round(1000/average*100)/100 : 0,
                    p95_frame_ms: Math.round(percentile(.95)*100)/100,
                    p99_frame_ms: Math.round(percentile(.99)*100)/100,
                    input_events: window.__jarvisInputCount || 0,
                    document_ready: document.readyState
                };
            }""")
            inputs = int(metrics.get("input_events", 0))
            page.screenshot(path=str(screenshot), full_page=True)
            if page.is_closed():
                errors.append("Browser page closed during the input soak")
            if errors:
                raise RuntimeError("; ".join(errors[:8]))
    finally:
        if browser is not None:
            browser.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report = [
        f"# Automated Gameplay Input Simulation — {studio.title()}",
        "",
        "- **Result:** PASS" if not errors else "- **Result:** FAIL",
        f"- **Date:** {now}",
        f"- **Duration:** {duration_seconds} seconds after initial input sequence",
        f"- **Page title:** {title or '(none)'}",
        f"- **Captured input events:** {inputs}",
        f"- **Animation-frame samples:** {metrics.get('frames', 0)}",
        f"- **Headless average FPS:** {metrics.get('average_fps', 0)}",
        f"- **Headless p95 frame time:** {metrics.get('p95_frame_ms', 0)} ms",
        f"- **Headless p99 frame time:** {metrics.get('p99_frame_ms', 0)} ms",
        "",
        "## Input sequence",
        "- Arrow Up, Arrow Right, Space, Arrow Left, Arrow Down, then first visible button when available.",
        "",
        "## Evidence limits",
        "- This checks that the browser remains responsive during repeatable input and records runtime errors.",
        "- It does not know each game's intended controls or prove that the core loop works.",
        "- Headless CI timing depends on virtualized runner load and is not a target-device benchmark.",
        "- These numbers do not certify 60 FPS. A reference-hardware benchmark is still required.",
        "",
        f"Screenshot: {screenshot.as_posix()}",
        "",
    ]
    return not errors, "\n".join(report)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True)
    parser.add_argument("--root", default="game/contenders")
    parser.add_argument("--screenshot-root", default="artifacts/gameplay-simulations")
    parser.add_argument("--duration", type=int, default=8)
    parser.add_argument("--report", default=None)
    args = parser.parse_args()
    try:
        passed, report = run_simulation(args.studio, args.root, args.screenshot_root, args.duration)
    except Exception as exc:
        passed = False
        report = (
            f"# Automated Gameplay Input Simulation — {args.studio.title()}\n\n"
            f"- **Result:** FAIL\n- **Reason:** {type(exc).__name__}: {str(exc)[:500]}\n"
        )
    target = Path(args.report) if args.report else Path(args.root) / args.studio / "SIMULATION_REPORT.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report, encoding="utf-8")
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
