#!/usr/bin/env python3
"""Godot-only game factory pipeline with Blender glTF handoff."""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIR = ROOT / "game" / "Godot"
PROJECT_FILE = PROJECT_DIR / "project.godot"
BLENDER_SCRIPT = ROOT / "scripts" / "blender" / "generate_godot_assets.py"
ARTIFACTS = PROJECT_DIR / "artifacts"
ASSET_DIR = PROJECT_DIR / "assets" / "generated"
GLB_PATH = ASSET_DIR / "jarvis_modular_city.glb"
MANIFEST_PATH = ASSET_DIR / "asset_manifest.json"
PREVIEW_PATH = ARTIFACTS / "Jarvis_City_Preview.png"
INSPECTION_PATH = ARTIFACTS / "godot_inspection.json"
PINNED_GODOT = "4.8"

def _available(candidate):
    if not candidate: return None
    path = Path(candidate).expanduser()
    return str(path.resolve()) if path.is_file() else shutil.which(candidate)

def find_godot(explicit=None):
    override = explicit or os.environ.get("GODOT_EXECUTABLE")
    for candidate in (override, "godot", "godot4", "Godot_v4.8-stable_linux.x86_64"):
        found = _available(candidate)
        if found: return found
    root = os.environ.get("GODOT_ROOT")
    if root:
        for name in ("godot", "godot4", "Godot.exe", "Godot.app/Contents/MacOS/Godot"):
            path = Path(root).expanduser() / name
            if path.is_file(): return str(path.resolve())
    return None

def find_blender(explicit=None):
    return _available(explicit or os.environ.get("BLENDER_EXECUTABLE") or "blender")

def run(command, timeout=600):
    print("+", subprocess.list2cmdline(command), flush=True)
    completed = subprocess.run(command, cwd=ROOT, env={**os.environ, "PYTHONUNBUFFERED":"1"},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False)
    output = completed.stdout or ""
    if output: print(output, end="" if output.endswith("\n") else "\n", flush=True)
    if completed.returncode:
        raise RuntimeError(f"Command failed with exit code {completed.returncode}: {output[-4000:]}")
    return output

def godot_version(executable):
    try:
        completed = subprocess.run([executable, "--version"], cwd=ROOT,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=15, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Could not query Godot version: {exc}") from exc
    version = (completed.stdout or "").strip().splitlines()
    if completed.returncode != 0 or not version:
        raise RuntimeError("Godot executable did not return a version string.")
    return version[0].strip()

def _godot_or_error(explicit=None):
    executable = find_godot(explicit)
    if not executable:
        raise RuntimeError("Godot 4.8 not found. Install the standard GDScript editor and set GODOT_EXECUTABLE or add godot to PATH.")
    version = godot_version(executable)
    if not version.startswith("4.8."):
        raise RuntimeError(f"Jarvis requires Godot 4.8; detected {version!r}.")
    return executable

def doctor(args):
    godot, blender = find_godot(args.godot), find_blender(args.blender)
    required = [PROJECT_DIR/"scenes/main.tscn", PROJECT_DIR/"scripts/player_controller.gd",
                PROJECT_DIR/"scripts/city_world.gd"]
    descriptor = PROJECT_FILE.read_text(encoding="utf-8") if PROJECT_FILE.is_file() else ""
    report = {"engine":"Godot", "required_version":PINNED_GODOT, "project":str(PROJECT_DIR),
        "project_exists":PROJECT_FILE.is_file(), "godot_executable":godot, "godot_version":godot_version(godot) if godot else None, "blender_executable":blender,
        "compatibility_renderer":'"gl_compatibility"' in descriptor,
        "required_project_files":{str(p.relative_to(ROOT)):p.is_file() for p in required},
        "generated_city_glb_exists":GLB_PATH.is_file(), "asset_manifest_exists":MANIFEST_PATH.is_file(),
        "ready_for_godot_validation":bool(godot and PROJECT_FILE.is_file() and all(p.is_file() for p in required) and godot_version(godot).startswith("4.8.")),
        "ready_for_blender_asset_generation":bool(blender),
        "limitations":["Executable discovery is not proof of successful import or gameplay.",
        "A headless smoke test is not a performance benchmark.",
        "60 FPS must be measured on the target computer and representative scenes."]}
    print(json.dumps(report, indent=2))
    return 0 if PROJECT_FILE.is_file() and all(p.is_file() for p in required) else 2

def generate_assets(args):
    blender = find_blender(args.blender)
    if not blender: raise RuntimeError("Blender not found. Set BLENDER_EXECUTABLE or add blender to PATH.")
    ASSET_DIR.mkdir(parents=True, exist_ok=True); ARTIFACTS.mkdir(parents=True, exist_ok=True)
    output = run([blender,"--background","--python",str(BLENDER_SCRIPT),"--",
        "--output-dir",str(ASSET_DIR),"--preview",str(PREVIEW_PATH)], timeout=1200)
    if "JARVIS_GODOT_ASSET_EXPORT_OK " not in output:
        raise RuntimeError("Blender exited without the Godot asset-export completion marker.")
    required_assets = [GLB_PATH, MANIFEST_PATH, PREVIEW_PATH,
        ASSET_DIR/"SM_Suburban_House.glb", ASSET_DIR/"SM_Zombie_01.glb",
        ASSET_DIR/"SM_Zombie_02.glb", ASSET_DIR/"SM_Zombie_03.glb"]
    for path in required_assets:
        if not path.is_file() or path.stat().st_size == 0: raise RuntimeError(f"Missing generated artifact: {path}")
    print("PASS: Blender generated the city kit, a suburban house, and three zombie character variants.")
    return 0

def import_assets(args):
    godot = _godot_or_error(args.godot)
    if not GLB_PATH.is_file(): raise RuntimeError("City GLB missing; run generate-assets first.")
    required_assets = [ASSET_DIR/"SM_Suburban_House.glb", ASSET_DIR/"SM_Zombie_01.glb", ASSET_DIR/"SM_Zombie_02.glb", ASSET_DIR/"SM_Zombie_03.glb"]
    missing = [str(path) for path in required_assets if not path.is_file()]
    if missing: raise RuntimeError("Generated character/environment assets missing: " + ", ".join(missing))
    output = run([godot,"--headless","--editor","--path",str(PROJECT_DIR),"--import","--quit"], timeout=900)
    if "ERROR:" in output or "Parse Error" in output: raise RuntimeError("Godot reported an asset import error.")
    print("PASS: Godot completed headless asset import.")
    return 0

def validate(args):
    godot = _godot_or_error(args.godot)
    if not PROJECT_FILE.is_file(): raise RuntimeError("Godot project.godot is missing.")
    output = run([godot,"--headless","--editor","--path",str(PROJECT_DIR),"--quit"], timeout=900)
    if any(marker in output for marker in ("SCRIPT ERROR:","Parse Error","ERROR:")):
        raise RuntimeError("Godot validation reported script, parse, or resource errors.")
    print("PASS: Godot editor loaded and validated the project.")
    return 0

def smoke_run(args):
    godot = _godot_or_error(args.godot)
    output = run([godot,"--headless","--path",str(PROJECT_DIR),"--quit-after",str(args.frames)], timeout=180)
    if any(marker in output for marker in ("SCRIPT ERROR:","Parse Error","ERROR:")):
        raise RuntimeError("Godot smoke run reported runtime errors.")
    print("PASS: Godot headless scene smoke run completed.")
    return 0

def inspect(args):
    godot = _godot_or_error(args.godot)
    output = run([godot,"--headless","--editor","--path",str(PROJECT_DIR),"--quit","--verbose"], timeout=900)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    report = {"engine":"Godot","required_version":PINNED_GODOT,"project":str(PROJECT_DIR),
        "scene":"res://scenes/main.tscn","project_exists":PROJECT_FILE.is_file(),
        "city_asset_exists":GLB_PATH.is_file(),"log_tail":output[-12000:]}
    INSPECTION_PATH.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0

def build(args):
    godot = _godot_or_error(args.godot)
    presets = PROJECT_DIR/"export_presets.cfg"
    if not presets.is_file() or f'name="{args.preset}"' not in presets.read_text(encoding="utf-8"):
        raise RuntimeError(f"Export preset {args.preset!r} is not configured in {presets}.")
    ARTIFACTS.mkdir(parents=True,exist_ok=True); output_path=ARTIFACTS/args.output
    run([godot,"--headless","--path",str(PROJECT_DIR),"--export-release",args.preset,str(output_path)],timeout=1800)
    if not output_path.is_file() or output_path.stat().st_size==0:
        raise RuntimeError("Godot export did not create the expected artifact.")
    print("PASS: exported",output_path)
    return 0

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",help="Godot executable override"); p.add_argument("--blender",help="Blender executable override")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("doctor","generate-assets","import-assets","validate","inspect"): sub.add_parser(name)
    smoke=sub.add_parser("run"); smoke.add_argument("--frames",type=int,default=180)
    export=sub.add_parser("build"); export.add_argument("--preset",required=True); export.add_argument("--output",default="JarvisGame")
    return p

def main(argv=None):
    args=parser().parse_args(argv)
    if args.command=="run" and not 1<=args.frames<=3600:
        print("ERROR: --frames must be between 1 and 3600",file=sys.stderr); return 2
    try:
        return {"doctor":doctor,"generate-assets":generate_assets,"import-assets":import_assets,
            "validate":validate,"run":smoke_run,"inspect":inspect,"build":build}[args.command](args)
    except (OSError,subprocess.SubprocessError,RuntimeError) as exc:
        print("ERROR:",exc,file=sys.stderr); return 1

if __name__=="__main__": raise SystemExit(main())
