"""Run bounded Godot validation inside a Bubblewrap isolation boundary.

The generated project is mounted read-only, copied into a fresh writable tmpfs,
and opened by a pinned Godot executable with network and the host home directory
unavailable. This is defense in depth, not a full resource quota or a guarantee
against every engine vulnerability.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Iterable

MAX_PROJECT_FILES = 256
MAX_PROJECT_BYTES = 32 * 1024 * 1024
DEFAULT_TIMEOUT_SECONDS = 600
GODOT_SANDBOX_SCRIPT = (
    "set -e; "
    "cp -a /source/. /workspace/; "
    "/opt/godot --headless --editor --path /workspace --quit; "
    "/opt/godot --headless --path /workspace --quit-after 180; "
    'if [ -n "${JARVIS_TEST_SCRIPT:-}" ]; then '
    '/opt/godot --headless --path /workspace --script "res://$JARVIS_TEST_SCRIPT"; '
    "fi"
)
ERROR_MARKERS = ("SCRIPT ERROR:", "Parse Error", "ERROR:")
TEST_SCRIPT_PATTERN = re.compile(r"^[A-Za-z0-9_./-]+$")


class GodotSandboxError(RuntimeError):
    """Raised when a contender cannot be safely or successfully validated."""


def _resolve_executable(candidate: str | None, names: Iterable[str]) -> str:
    if candidate:
        path = Path(candidate).expanduser()
        if not path.is_file():
            raise GodotSandboxError(f"Executable does not exist: {candidate}")
        return str(path.resolve())
    for name in names:
        local_path = Path(name).expanduser()
        if local_path.is_file():
            return str(local_path.resolve())
        found = shutil.which(name)
        if found:
            return str(Path(found).resolve())
    raise GodotSandboxError("Godot 4.8 or Bubblewrap (bwrap) is not installed.")


def _check_project_tree(project: Path) -> None:
    if not project.is_dir() or project.is_symlink():
        raise GodotSandboxError("Project directory must be a real directory.")
    if not (project / "project.godot").is_file():
        raise GodotSandboxError("Godot contender is missing project.godot.")
    count = 0
    total = 0
    for root, dirs, files in os.walk(project, followlinks=False):
        base = Path(root)
        for name in list(dirs):
            path = base / name
            if path.is_symlink():
                raise GodotSandboxError(f"Symbolic links are not allowed: {path.relative_to(project)}")
            if name in {".git", ".godot"}:
                dirs.remove(name)
                raise GodotSandboxError(f"Generated or repository metadata is not accepted: {name}")
        for name in files:
            path = base / name
            if path.is_symlink():
                raise GodotSandboxError(f"Symbolic links are not allowed: {path.relative_to(project)}")
            if not path.is_file():
                raise GodotSandboxError(f"Only regular files are allowed: {path.relative_to(project)}")
            count += 1
            total += path.stat().st_size
            if count > MAX_PROJECT_FILES:
                raise GodotSandboxError(f"Project exceeds {MAX_PROJECT_FILES} files.")
            if total > MAX_PROJECT_BYTES:
                raise GodotSandboxError(f"Project exceeds {MAX_PROJECT_BYTES} bytes.")


def _validate_test_script(project: Path, test_script: str | None) -> str | None:
    if test_script is None:
        return None
    if (not isinstance(test_script, str) or not TEST_SCRIPT_PATTERN.fullmatch(test_script)
            or "\\" in test_script):
        raise GodotSandboxError("Behavior test must be a safe relative GDScript path.")
    relative = PurePosixPath(test_script)
    if relative.is_absolute() or any(part in ("", ".", "..") for part in relative.parts):
        raise GodotSandboxError("Behavior test path cannot be absolute or traverse directories.")
    target = project
    for part in relative.parts:
        target = target / part
        if target.is_symlink():
            raise GodotSandboxError("Behavior test cannot traverse symbolic links.")
    if not target.is_file() or target.suffix != ".gd" or project not in target.resolve().parents:
        raise GodotSandboxError("Behavior test must identify an existing in-project .gd file.")
    return relative.as_posix()


def _sandbox_command(
    project: Path, godot: str, bwrap: str, test_script: str | None = None
) -> list[str]:
    command = [bwrap, "--die-with-parent", "--unshare-all", "--clearenv"]
    for system_path in ("/usr", "/bin", "/lib", "/lib64", "/etc"):
        if Path(system_path).exists():
            command.extend(["--ro-bind", system_path, system_path])
    command.extend([
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--dir", "/home",
        "--dir", "/home/sandbox",
        "--dir", "/opt",
        "--dir", "/workspace",
        "--ro-bind", str(project), "/source",
        "--ro-bind", godot, "/opt/godot",
        "--setenv", "HOME", "/home/sandbox",
        "--setenv", "XDG_CACHE_HOME", "/tmp/cache",
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "JARVIS_TEST_SCRIPT", test_script or "",
        "--chdir", "/workspace",
        "/bin/sh", "-c", GODOT_SANDBOX_SCRIPT,
    ])
    return command


def validate_godot_project(
    project_dir: str | Path,
    godot_executable: str | None = None,
    bwrap_executable: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    test_script: str | None = None,
) -> dict[str, object]:
    """Validate editor import, a scene smoke run, and optionally a trusted test script.

    A missing sandbox, missing Godot executable, timeout, engine error, or
    non-zero exit fails closed. The function never falls back to unsandboxed
    execution. The optional test script must be an existing in-project GDScript.
    """
    if not isinstance(timeout, int) or not 1 <= timeout <= 900:
        raise ValueError("timeout must be between 1 and 900 seconds")
    project = Path(project_dir).expanduser().resolve()
    _check_project_tree(project)
    test_script = _validate_test_script(project, test_script)
    godot = _resolve_executable(
        godot_executable or os.environ.get("GODOT_EXECUTABLE"),
        ("godot", "godot4", "Godot_v4.8-stable_linux.x86_64",
         str(Path.home() / "Godot" / "Godot_v4.8-stable_linux.x86_64")),
    )
    bwrap = _resolve_executable(bwrap_executable, ("bwrap",))
    try:
        version = subprocess.run(
            [godot, "--version"], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", timeout=15, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GodotSandboxError(f"Could not query Godot version: {exc}") from exc
    version_text = (version.stdout or "").strip()
    if version.returncode or not version_text.startswith("4.8."):
        raise GodotSandboxError(f"Jarvis requires Godot 4.8; detected {version_text or 'unknown'}.")
    command = _sandbox_command(project, godot, bwrap, test_script)
    try:
        completed = subprocess.run(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        raise GodotSandboxError(
            f"Sandboxed Godot validation timed out after {timeout}s: {str(output)[-3000:]}"
        ) from exc
    except OSError as exc:
        raise GodotSandboxError(f"Could not start Bubblewrap sandbox: {exc}") from exc
    output = completed.stdout or ""
    if completed.returncode:
        raise GodotSandboxError(
            f"Sandboxed Godot validation exited {completed.returncode}: {output[-4000:]}"
        )
    if any(marker in output for marker in ERROR_MARKERS):
        raise GodotSandboxError(
            "Sandboxed Godot validation reported an engine/script error: " + output[-4000:]
        )
    checks = ["editor_import_validation", "headless_scene_smoke"]
    if test_script:
        checks.append("behavior_test_script")
    return {
        "status": "passed",
        "engine": "Godot",
        "version": version_text.splitlines()[0],
        "sandbox": "bubblewrap",
        "network_isolated": True,
        "host_home_hidden": True,
        "checks": checks,
        "behavior_test": test_script or "not_run",
        "human_playtest": "not_run",
        "fps_benchmark": "not_run",
        "log_tail": output[-4000:],
    }
