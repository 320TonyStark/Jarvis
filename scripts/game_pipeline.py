#!/usr/bin/env python3
"""Jarvis UE5 + Blender production pipeline driver.

Commands:
  python scripts/game_pipeline.py doctor
  python scripts/game_pipeline.py generate-assets
  python scripts/game_pipeline.py import-assets
  python scripts/game_pipeline.py build

Configure BLENDER_EXECUTABLE and UNREAL_EDITOR_CMD, or UE_ROOT. This driver
never downloads software, changes engine versions, or claims an unrun build.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "game" / "Unreal" / "EpicGame.uproject"
BLENDER_SCRIPT = ROOT / "scripts" / "blender" / "generate_city_assets.py"
IMPORT_SCRIPT = ROOT / "game" / "Unreal" / "Scripts" / "import_blender_assets.py"
EXPORT_DIR = ROOT / "game" / "Unreal" / "Artifacts" / "BlenderExports"
FBX_PATH = EXPORT_DIR / "Jarvis_Modular_City.fbx"
MANIFEST_PATH = EXPORT_DIR / "asset_manifest.json"
PREVIEW_PATH = EXPORT_DIR / "Jarvis_Modular_City_Preview.png"\nEDITOR_SCRIPTS = ROOT / "game" / "Unreal" / "Scripts"\nINSPECTION_SCRIPT = EDITOR_SCRIPTS / "inspect_editor.py"\nINSPECTION_DIR = ROOT / "game" / "Unreal" / "Artifacts" / "UnrealEditor"\nINSPECTION_PATH = INSPECTION_DIR / "editor_inspection.json"


def find_blender(explicit: str | None = None) -> str | None:
    candidate = explicit or os.environ.get("BLENDER_EXECUTABLE") or shutil.which("blender")
    return candidate if candidate and (Path(candidate).exists() or shutil.which(candidate)) else None


PLATFORM_CONFIG = {
    "Windows": {
        "build_script": Path("Engine/Build/BatchFiles/Build.bat"),
        "ue_platform": "Win64",
        "editor_binary": Path("Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
    },
    "Linux": {
        "build_script": Path("Engine/Build/BatchFiles/Linux/Build.sh"),
        "ue_platform": "Linux",
        "editor_binary": Path("Engine/Binaries/Linux/UnrealEditor-Cmd"),
    },
    "Darwin": {
        "build_script": Path("Engine/Build/BatchFiles/Mac/Build.sh"),
        "ue_platform": "Mac",
        "editor_binary": Path("Engine/Binaries/Mac/UnrealEditor-Cmd"),
    },
}


def platform_config(system: str | None = None) -> dict[str, str | Path] | None:
    """Return the supported Unreal paths and target name for a host OS."""
    return PLATFORM_CONFIG.get(system or platform.system())


def find_editor(explicit: str | None = None) -> str | None:
    candidate = explicit or os.environ.get("UNREAL_EDITOR_CMD")
    if candidate and (Path(candidate).exists() or shutil.which(candidate)):
        return candidate
    root = os.environ.get("UE_ROOT")
    if root:
        config = platform_config()
        candidates = [Path(root) / config["editor_binary"]] if config else []
        binary_dir = Path(root) / "Engine" / "Binaries"
        candidates.extend((
            binary_dir / "Win64" / "UnrealEditor-Cmd.exe",
            binary_dir / "Linux" / "UnrealEditor-Cmd",
            binary_dir / "Mac" / "UnrealEditor-Cmd",
        ))
        for path in dict.fromkeys(candidates):
            if path.is_file():
                return str(path)
    return shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor-Cmd.exe")


def build_tool(system: str | None = None) -> str | None:
    root = os.environ.get("UE_ROOT")
    config = platform_config(system)
    if not root or not config:
        return None
    path = Path(root) / config["build_script"]
    return str(path) if path.is_file() else None


def run(command: list[str], env: dict[str, str] | None = None) -> str:
    """Run a tool, stream its captured output, and return the complete log text."""
    print("+", subprocess.list2cmdline(command), flush=True)
    completed = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = completed.stdout or ""
    if output:
        print(output, end="" if output.endswith("\n") else "\n", flush=True)
    return output


def doctor(args: argparse.Namespace) -> int:
    blender = find_blender(args.blender)
    editor = find_editor(args.unreal_editor)
    builder = build_tool()
    descriptor = json.loads(PROJECT.read_text(encoding="utf-8")) if PROJECT.is_file() else {}
    enabled_plugins = {
        plugin.get("Name") for plugin in descriptor.get("Plugins", [])
        if plugin.get("Enabled")
    }
    python_plugins_enabled = {
        "PythonScriptPlugin", "EditorScriptingUtilities"
    }.issubset(enabled_plugins)
    report = {
        "project": str(PROJECT),
        "project_exists": PROJECT.is_file(),
        "engine_association": descriptor.get("EngineAssociation", "unknown"),
        "blender": blender,
        "unreal_editor_cmd": editor,
        "unreal_build_tool": builder,
        "fbx_export_exists": FBX_PATH.is_file(),
        "asset_manifest_exists": MANIFEST_PATH.is_file(),
        "import_script_exists": IMPORT_SCRIPT.is_file(),
        "unreal_python_plugins_enabled": python_plugins_enabled,
        "ready_for_asset_generation": bool(blender),
        "ready_for_unreal_import": bool(
            editor and python_plugins_enabled and FBX_PATH.is_file()
            and MANIFEST_PATH.is_file() and IMPORT_SCRIPT.is_file()
        ),
        "ready_for_ue_build": bool(builder and PROJECT.is_file()),
        "limitations": [
            "A detected executable is not proof of a successful build.",
            "Unreal import requires the Python Editor Script Plugin to be enabled.",
            "Editor compilation and runtime playtesting must be verified on the target machine."
        ],
    }
    print(json.dumps(report, indent=2))
    return 0 if report["project_exists"] else 2


def generate_assets(args: argparse.Namespace) -> int:
    blender = find_blender(args.blender)
    if not blender:
        raise RuntimeError("Blender not found. Install Blender and set BLENDER_EXECUTABLE or add blender to PATH.")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    output = run([blender, "--background", "--python", str(BLENDER_SCRIPT), "--",
                  "--output-dir", str(EXPORT_DIR)])
    if "JARVIS_BLENDER_EXPORT_OK " not in output:
        raise RuntimeError("Blender exited without its JARVIS_BLENDER_EXPORT_OK completion marker.")
    if not FBX_PATH.is_file() or not MANIFEST_PATH.is_file() or not PREVIEW_PATH.is_file():
        raise RuntimeError("Blender did not produce the expected FBX, asset manifest, and preview PNG.")
    print("PASS: Blender generated", FBX_PATH, "and preview", PREVIEW_PATH)
    return 0


def import_assets(args: argparse.Namespace) -> int:
    editor = find_editor(args.unreal_editor)
    if not editor:
        raise RuntimeError("UnrealEditor-Cmd not found. Set UNREAL_EDITOR_CMD or UE_ROOT.")
    if not FBX_PATH.is_file() or not MANIFEST_PATH.is_file():
        raise RuntimeError("FBX or asset manifest missing. Run generate-assets first.")
    env = os.environ.copy()
    env["JARVIS_FBX_PATH"] = str(FBX_PATH)
    env["JARVIS_MANIFEST_PATH"] = str(MANIFEST_PATH)
    env["JARVIS_IMPORT_DEST"] = args.destination
    output = run([editor, str(PROJECT), "-unattended", "-nop4", "-nosplash", "-NullRHI",
                  "-ExecutePythonScript=" + str(IMPORT_SCRIPT), "-log"], env=env)
    if "JARVIS_UNREAL_IMPORT_OK " not in output:
        raise RuntimeError(
            "Unreal exited without its JARVIS_UNREAL_IMPORT_OK completion marker. "
            "Inspect the editor log; a zero exit code alone does not prove assets were imported."
        )
    return 0


def inspect_editor(args: argparse.Namespace) -> int:
    """Run a bounded headless Unreal inspection and persist its actor inventory."""
    editor = find_editor(args.unreal_editor)
    if not editor:
        raise RuntimeError("UnrealEditor-Cmd not found. Set UNREAL_EDITOR_CMD or UE_ROOT.")
    if not INSPECTION_SCRIPT.is_file():
        raise RuntimeError("Unreal Editor inspection script is missing.")
    INSPECTION_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["JARVIS_EDITOR_INSPECTION_PATH"] = str(INSPECTION_PATH)
    output = run([editor, str(PROJECT), "-unattended", "-nop4", "-nosplash",
                  "-NullRHI", "-ExecutePythonScript=" + str(INSPECTION_SCRIPT), "-log"], env=env)
    if "JARVIS_EDITOR_INSPECTION_OK " not in output or not INSPECTION_PATH.is_file():
        raise RuntimeError("Unreal did not produce a verified editor inspection report.")
    report = json.loads(INSPECTION_PATH.read_text(encoding="utf-8"))
    print("PASS: inspected", report.get("actor_count", 0), "actors in", report.get("level"))
    return 0


def build(args: argparse.Namespace) -> int:
    tool = build_tool()
    if not tool:
        raise RuntimeError("UE_ROOT must point to an installed UE 5.9 directory containing the platform Build script.")
    target = "EpicGameEditor"
    config = platform_config()
    if not config:
        raise RuntimeError(
            f"Unsupported host platform {platform.system()!r}; supported: Windows, Linux, Darwin (macOS)."
        )
    run([tool, target, str(config["ue_platform"]), "Development",
         "-Project=" + str(PROJECT), "-WaitMutex"])
    print("PASS: Unreal build command exited successfully. Launch and gameplay tests are still separate gates.")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender", help="Blender executable override")
    p.add_argument("--unreal-editor", help="UnrealEditor-Cmd executable override")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Inspect installed tools and project readiness")
    sub.add_parser("generate-assets", help="Run Blender headlessly and export the modular city FBX")
    imp = sub.add_parser("import-assets", help="Import the generated FBX into the UE project")
    imp.add_argument("--destination", default="/Game/Generated/City")
    sub.add_parser("build", help="Compile the UE editor target using UE_ROOT")\n    sub.add_parser("inspect-editor", help="Inspect the loaded Unreal level and save an actor inventory")
    return p


def main() -> int:
    args = parser().parse_args()
    try:
        return {"doctor": doctor, "generate-assets": generate_assets,
                "import-assets": import_assets, "build": build, "inspect-editor": inspect_editor}[args.command](args)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
