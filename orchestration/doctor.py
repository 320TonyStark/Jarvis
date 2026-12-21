#!/usr/bin/env python3
"""Check whether this machine is ready to run the local Jarvis worker."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_MODEL = "qwen2.5-coder:1.5b"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"


def check_python() -> dict[str, Any]:
    supported = sys.version_info >= (3, 10)
    return {
        "name": "python",
        "ok": supported,
        "detail": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "required": "3.10+",
    }


def check_sqlite() -> dict[str, Any]:
    try:
        version = sqlite3.sqlite_version
        with sqlite3.connect(":memory:") as connection:
            connection.execute("SELECT 1").fetchone()
        return {"name": "sqlite", "ok": True, "detail": version}
    except sqlite3.Error as exc:
        return {"name": "sqlite", "ok": False, "detail": str(exc)[:200]}


def check_workspace(path: str | Path) -> dict[str, Any]:
    directory = Path(path).expanduser().resolve()
    try:
        directory.mkdir(parents=True, exist_ok=True)
        descriptor, probe = tempfile.mkstemp(prefix=".jarvis-doctor-", dir=directory)
        os.close(descriptor)
        Path(probe).unlink()
        return {"name": "workspace", "ok": True, "detail": str(directory)}
    except OSError as exc:
        return {"name": "workspace", "ok": False, "detail": str(exc)[:200]}


def check_ollama(base_url: str, model: str, timeout: float = 3.0) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/api/tags"
    request = Request(url, headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            raise ValueError("Ollama /api/tags response did not contain a models list")
        names = {
            item.get("name") for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
        installed = model in names or any(
            name.split(":", 1)[0] == model.split(":", 1)[0] and
            ":" not in model and ":" in name
            for name in names
        )
        return {
            "name": "ollama_model",
            "ok": installed,
            "detail": f"{model} installed" if installed else f"{model} not found; installed: {', '.join(sorted(names)) or 'none'}",
        }
    except (OSError, URLError, ValueError, json.JSONDecodeError) as exc:
        return {
            "name": "ollama_model",
            "ok": False,
            "detail": f"Could not verify Ollama at {base_url}: {str(exc)[:180]}",
        }


def run_checks(
    model: str = DEFAULT_MODEL,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    workspace: str | Path = "game/contenders",
    skip_ollama: bool = False,
) -> dict[str, Any]:
    checks = [check_python(), check_sqlite(), check_workspace(workspace)]
    if not skip_ollama:
        checks.append(check_ollama(ollama_url, model))
    return {
        "status": "ready" if all(item["ok"] for item in checks) else "not_ready",
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL))
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_URL", DEFAULT_OLLAMA_URL))
    parser.add_argument("--workspace", default="game/contenders")
    parser.add_argument("--skip-ollama", action="store_true",
                        help="run offline prerequisite checks without contacting Ollama")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)
    report = run_checks(args.model, args.ollama_url, args.workspace, args.skip_ollama)
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("Jarvis readiness: " + report["status"].upper())
        for item in report["checks"]:
            print(f"[{'OK' if item['ok'] else 'FAIL'}] {item['name']}: {item['detail']}")
        if report["status"] != "ready":
            print("Fix the failed checks, then run this command again.")
    return 0 if report["status"] == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
