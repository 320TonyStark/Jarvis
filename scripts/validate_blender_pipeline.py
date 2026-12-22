#!/usr/bin/env python3
"""Offline structural validation for the Blender-to-Unreal asset pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = ROOT / "game" / "Blender"
EXPORTER = BLENDER / "scripts" / "export_assets.py"


def validate():
    required = (BLENDER / "README.md", EXPORTER)
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    if missing:
        raise AssertionError(f"Missing Blender pipeline files: {missing}")

    source = EXPORTER.read_text(encoding="utf-8")
    for token in (
        "import bpy",
        "bpy.ops.export_scene.fbx",
        "jarvis-assets.json",
        "schemaVersion",
        "object_metadata",
        "parse_args",
        "output-dir",
        "used_filenames",
        "destination.is_file()",
        "hasArmature",
        "animationBaked",
    ):
        assert token in source, f"Blender exporter is missing {token!r}"

    docs = (BLENDER / "README.md").read_text(encoding="utf-8")
    assert "Unreal Engine 5.9" in docs
    assert "blender --background" in docs
    assert "does not execute arbitrary scripts" in docs
    return True


if __name__ == "__main__":
    validate()
    print("PASS: Blender FBX exporter and Unreal handoff documentation are present.")
    print("NOTE: Blender export itself requires Blender and a real .blend scene.")
