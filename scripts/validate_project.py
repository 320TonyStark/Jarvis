#!/usr/bin/env python3
"""Validate the GAME FACTORY 500 repository foundation without external dependencies."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = [
    "README.md", "VISION.md", "ARCHITECTURE.md", "CONTRIBUTING.md",
    "agents/registry/agents.json", "orchestration/config.json",
    "orchestration/README.md", "shared-memory/README.md",
    "testing/quality-gates.md", "benchmarks/performance-budget.md",
    "game/README.md", "game/Unreal/EpicGame.uproject",
    "game/Unreal/README.md", "game/Unreal/PIPELINE.md",
    "game/Unreal/Scripts/import_blender_assets.py",
    "scripts/validate_unreal_project.py", "scripts/game_pipeline.py",
    "scripts/blender/generate_city_assets.py", "tests/test_game_pipeline.py",
]


def main():
    missing = [p for p in REQUIRED_FILES if not (ROOT / p).is_file()]
    if missing:
        raise SystemExit("Missing required files: " + ", ".join(missing))
    registry = json.loads((ROOT / "agents/registry/agents.json").read_text(encoding="utf-8"))
    agents = registry["agents"]
    ids = [a["id"] for a in agents]
    assert len(agents) == 500, f"Expected 500 registered identities, found {len(agents)}"
    assert len(ids) == len(set(ids)), "Agent IDs must be unique"
    counts = {}
    for agent in agents:
        for key in ("id", "studio", "specialization", "status", "execution_state"):
            assert agent.get(key), f"{agent.get('id', 'unknown')} missing {key}"
        counts[agent["studio"]] = counts.get(agent["studio"], 0) + 1
        assert agent["status"] == "registered"
        assert agent["execution_state"] == "not_started"
    assert len(counts) == 10, f"Expected 10 studios, found {len(counts)}"
    assert all(n == 50 for n in counts.values()), f"Expected 50 identities per studio: {counts}"
    config = json.loads((ROOT / "orchestration/config.json").read_text(encoding="utf-8"))
    assert config["worker_pool"]["initial_concurrency"] >= 1
    assert config["worker_pool"]["initial_concurrency"] <= config["worker_pool"]["maximum"]
    subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_unreal_project.py")], cwd=ROOT, check=True)
    print("PASS: repository foundation, 500 identities, 10 studios, orchestration config, and UE5 project structure are valid.")


if __name__ == "__main__":
    main()
