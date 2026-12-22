#!/usr/bin/env python3
"""Validate the Jarvis repository foundation and Godot game project."""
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
    "game/README.md", "game/GODOT_PIPELINE.md", "game/Godot/project.godot",
    "game/Godot/scenes/main.tscn", "game/Godot/scenes/interior_room.tscn",
    "game/Godot/scenes/city_hud.tscn", "game/Godot/scripts/player_controller.gd",
    "game/Godot/scripts/city_world.gd", "game/Godot/scripts/game_state.gd",
    "game/Godot/scripts/pedestrian.gd", "game/Godot/scripts/traffic_car.gd", "game/Godot/scripts/driveable_car.gd",
    "game/Godot/scripts/interior_room.gd", "scripts/game_pipeline.py",
    "scripts/blender/generate_godot_assets.py", "tests/test_game_pipeline.py",
    "tests/test_godot_project.py",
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
    project = (ROOT / "game/Godot/project.godot").read_text(encoding="utf-8")
    assert '"gl_compatibility"' in project, "Godot Compatibility renderer must remain enabled"
    assert '"4.8"' in project, "Godot project version must remain pinned to 4.8"
    subprocess.run([sys.executable, str(ROOT / "scripts/game_pipeline.py"), "doctor"], cwd=ROOT, check=True)
    print("PASS: repository foundation, 500 identities, orchestration config, and Godot 4.8 project structure are valid.")

if __name__ == "__main__":
    main()
