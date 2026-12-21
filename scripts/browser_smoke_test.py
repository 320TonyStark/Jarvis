#!/usr/bin/env python3
"""Open one generated game in Chromium and record a truthful smoke-test report."""
from __future__ import annotations

import argparse
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def run_browser_check(studio: str, root: str | Path = "game/contenders",
                      screenshot_root: str | Path = "artifacts/browser-playtests") -> tuple[bool, str]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Browser testing needs Playwright. Install it with: python -m pip install playwright"
        ) from exc

    game_dir = (Path(root) / studio).resolve()
    index = game_dir / "index.html"
    if not index.is_file():
        raise FileNotFoundError(f"Missing game entry page: {index}")

    screenshots = Path(screenshot_root)
    screenshots.mkdir(parents=True, exist_ok=True)
    screenshot = screenshots / f"{studio}.png"
    errors: list[str] = []
    checks: list[str] = []
    title = ""
    browser_version = "unknown"
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        partial(SimpleHTTPRequestHandler, directory=str(game_dir)),
    )
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    passed = False
    browser = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            browser_version = browser.version
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda error: errors.append("Browser error: " + str(error)[:300]))
            page.on(
                "console",
                lambda message: errors.append("Console error: " + message.text[:300])
                if message.type == "error" else None,
            )
            response = page.goto(
                f"http://127.0.0.1:{server.server_port}/index.html",
                wait_until="networkidle",
                timeout=30000,
            )
            if response is None or not response.ok:
                raise RuntimeError(
                    "The game page did not load successfully"
                    if response is None else f"The game page returned HTTP {response.status}"
                )
            checks.append("The game opened in a real Chromium browser.")
            page.wait_for_timeout(750)
            title = page.title().strip()
            if title:
                checks.append("The game page has a title.")
            visible = page.locator("body").inner_text(timeout=5000).strip()
            canvas_count = page.locator("canvas").count()
            controls_count = page.locator(
                "button, input, select, textarea, [role=button], a[href]"
            ).count()
            if not visible and not canvas_count and not controls_count:
                raise RuntimeError("The game page appears blank: no visible text, canvas, or controls.")
            checks.append(
                f"The page is not blank ({canvas_count} canvas element(s), "
                f"{controls_count} visible control(s))."
            )
            buttons = page.locator("button:visible")
            if buttons.count():
                try:
                    buttons.first.click(timeout=1500)
                    checks.append("The first visible button accepted a click.")
                except Exception:
                    checks.append("A visible button was present but could not be clicked automatically.")
            page.keyboard.press("ArrowRight")
            page.keyboard.press("Space")
            page.wait_for_timeout(250)
            checks.append("The browser accepted basic keyboard input.")
            page.screenshot(path=str(screenshot), full_page=True)
            checks.append("A screenshot was saved for review.")
            if errors:
                raise RuntimeError("; ".join(errors[:5]))
            checks.append("No browser JavaScript errors or console errors were detected.")
            passed = True
    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report = [
        f"# Browser Smoke Test — {studio.title()}",
        "",
        f"- **Result:** {'PASS' if passed else 'FAIL'}",
        f"- **Date:** {now}",
        f"- **Browser:** Chromium {browser_version}",
        f"- **Page title:** {title or '(none)'}",
        "",
        "## Checks actually performed",
        *[f"- {item}" for item in checks],
        "",
        "## Scope",
        "This is an automated browser smoke test, not a full playtest. It confirms that the page opens, is not blank, accepts basic input, and does not report browser errors. It does not prove that the game is fun, balanced, complete, or free of gameplay bugs. Extended playtesting, simulations, peer reviews, and revision rounds remain separate stages.",
        "",
        f"Screenshot: {screenshot.as_posix()} (also uploaded as a workflow artifact).",
        "",
    ]
    return passed, "\n".join(report)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True)
    parser.add_argument("--root", default="game/contenders")
    parser.add_argument("--screenshot-root", default="artifacts/browser-playtests")
    parser.add_argument("--report", default=None)
    args = parser.parse_args()
    try:
        passed, report = run_browser_check(args.studio, args.root, args.screenshot_root)
    except Exception as exc:
        passed = False
        report = "\n".join([
            f"# Browser Smoke Test — {args.studio.title()}",
            "",
            "- **Result:** FAIL",
            f"- **Date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"- **Reason:** {type(exc).__name__}: {str(exc)[:500]}",
            "",
            "The automated browser check could not complete. This is recorded as a failure, not a successful playtest.",
            "",
        ])
    report_path = Path(args.report) if args.report else Path(args.root) / args.studio / "PLAYTEST_REPORT.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
