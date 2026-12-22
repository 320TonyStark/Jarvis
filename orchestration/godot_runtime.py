"""Safe Linux desktop lifecycle controls for the fixed Jarvis Godot project."""
from __future__ import annotations
import json, os, shutil, signal, subprocess, sys, time
from pathlib import Path
from typing import Any
from scripts.game_pipeline import find_godot, godot_version

MAX_LOG_BYTES=2_000_000
MAX_SCREENSHOT_BYTES=10_000_000

class GodotRuntimeError(RuntimeError):
    """A bounded local Godot runtime operation failed."""

class GodotRuntime:
    """Manage only the configured Godot project; never accept arbitrary commands or paths."""
    def __init__(self, project_root: str | Path):
        self.root=Path(project_root).resolve()
        self.project=self.root/"game"/"Godot"
        self.state_dir=Path.home()/".local"/"state"/"jarvis"
        self.state_file=self.state_dir/"godot_runtime.json"
        self.log_file=self.state_dir/"godot_runtime.log"

    def _require_linux(self):
        if not sys.platform.startswith("linux"):
            raise GodotRuntimeError("Desktop runtime control is supported on Linux only.")
        if not (self.project/"project.godot").is_file():
            raise GodotRuntimeError("Jarvis Godot project is missing.")

    def _read_state(self):
        try: state=json.loads(self.state_file.read_text(encoding="utf-8"))
        except FileNotFoundError: return None
        except (OSError,json.JSONDecodeError) as exc: raise GodotRuntimeError(f"Invalid runtime state: {exc}") from exc
        if not isinstance(state,dict) or not isinstance(state.get("pid"),int):
            raise GodotRuntimeError("Runtime state file is malformed.")
        return state

    @staticmethod
    def _matches(pid: int,state: dict[str,Any])->bool:
        proc=Path("/proc")/str(pid)
        try:
            executable=str((proc/"exe").resolve())
            command=(proc/"cmdline").read_bytes().replace(b"\0",b" ").decode("utf-8","replace")
        except OSError: return False
        return bool(state.get("executable") and state.get("project") and
                    executable==state["executable"] and state["project"] in command)

    def status(self):
        self._require_linux()
        state=self._read_state()
        if state is None: return {"running":False,"managed_process":False,"message":"No managed Godot process is recorded."}
        running=self._matches(state["pid"],state)
        return {"running":running,"managed_process":True,"pid":state["pid"] if running else None,
                "started_at":state.get("started_at"),"project":str(self.project),"log_file":str(self.log_file)}

    def launch(self):
        self._require_linux()
        if self.status()["running"]: return {"started":False,"already_running":True,**self.status()}
        executable=find_godot()
        if not executable: raise GodotRuntimeError("Godot not found on PATH; set GODOT_EXECUTABLE.")
        version=godot_version(executable)
        if not version.startswith("4.8."): raise GodotRuntimeError(f"Jarvis requires Godot 4.8; detected {version!r}.")
        self.state_dir.mkdir(parents=True,exist_ok=True)
        try:
            with self.log_file.open("ab") as log:
                process=subprocess.Popen([executable,"--path",str(self.project)],cwd=str(self.project),
                    stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                    start_new_session=True,close_fds=True)
        except OSError as exc: raise GodotRuntimeError(f"Could not launch Godot: {exc}") from exc
        state={"pid":process.pid,"executable":str(Path(executable).resolve()),
               "project":str(self.project),"started_at":time.time()}
        temporary=self.state_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(state,indent=2)+"\n",encoding="utf-8")
        os.chmod(temporary,0o600); temporary.replace(self.state_file)
        time.sleep(.2)
        if process.poll() is not None:
            raise GodotRuntimeError(f"Godot exited during startup (code {process.returncode}). Log tail:\n{self.read_log()[-3000:]}")
        return {"started":True,"pid":process.pid,"version":version,"project":str(self.project),"log_file":str(self.log_file)}

    def stop(self):
        self._require_linux()
        state=self._read_state()
        if state is None: return {"stopped":False,"running":False,"message":"No managed process is recorded."}
        pid=state["pid"]
        if not self._matches(pid,state): return {"stopped":False,"running":False,"message":"Godot is already stopped; no signal sent."}
        try: os.kill(pid,signal.SIGTERM)
        except ProcessLookupError: return {"stopped":False,"running":False,"message":"Godot exited before stop request."}
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if not self._matches(pid,state): return {"stopped":True,"running":False,"pid":pid}
            time.sleep(.1)
        raise GodotRuntimeError("Godot did not exit within 8 seconds; it was not force-killed.")

    def read_log(self):
        try:
            size=self.log_file.stat().st_size
            with self.log_file.open("rb") as stream:
                if size>MAX_LOG_BYTES: stream.seek(-MAX_LOG_BYTES,os.SEEK_END)
                return stream.read(MAX_LOG_BYTES).decode("utf-8","replace")
        except FileNotFoundError: return "No Godot runtime log exists yet."
        except OSError as exc: raise GodotRuntimeError(f"Could not read Godot log: {exc}") from exc

    def capture_active_window(self):
        self._require_linux()
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise GodotRuntimeError("No Linux desktop display is available.")
        self.state_dir.mkdir(parents=True,exist_ok=True)
        if not self.status()["running"]:
            raise GodotRuntimeError("Jarvis Godot is not running; launch it before capturing the game window.")
        output=self.state_dir/"godot_active_window.png"
        output.unlink(missing_ok=True)
        candidates=[("gnome-screenshot",["-w","-f",str(output)]),
                    ("xfce4-screenshooter",["-w","-s",str(output)]),("scrot",["-u",str(output)])]
        errors=[]
        for binary,args in candidates:
            executable=shutil.which(binary)
            if not executable: continue
            try: result=subprocess.run([executable,*args],stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20,check=False)
            except (OSError,subprocess.TimeoutExpired) as exc: errors.append(f"{binary}: {exc}"); continue
            if result.returncode==0 and output.is_file():
                data=output.read_bytes()
                if data.startswith(b"\x89PNG\r\n\x1a\n") and 0<len(data)<=MAX_SCREENSHOT_BYTES: return data
                errors.append(f"{binary}: invalid or oversized PNG")
            else: errors.append(f"{binary}: exit {result.returncode}")
        detail="; ".join(errors) if errors else "No supported screenshot utility found."
        raise GodotRuntimeError("Could not capture active window. Install gnome-screenshot, xfce4-screenshooter, or scrot. "+detail)
