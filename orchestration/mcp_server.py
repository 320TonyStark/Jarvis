#!/usr/bin/env python3
"""Dependency-free MCP stdio server for Jarvis task queue and Godot game factory."""
from __future__ import annotations
import argparse, base64, json, math, os, subprocess, sys
from pathlib import Path
from typing import Any
from orchestration.local_queue import LocalTaskQueue, QueueError

PROTOCOL_VERSION="2024-11-05"
SERVER_INFO={"name":"jarvis-godot-bridge","version":"2.0.0"}
MAX_LINE_BYTES=1_000_000
MAX_PAYLOAD_BYTES=40_000
MAX_LIST_ITEMS=100

def _json_text(value: Any) -> str:
    return json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)

def _finite_float(value: str) -> float:
    number=float(value)
    if not math.isfinite(number): raise ValueError("Non-finite JSON numbers are not permitted")
    return number

def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON numeric constant: {value}")

class JarvisMCPServer:
    def __init__(self,queue: LocalTaskQueue):
        self.queue=queue
        self.initialized=False
        self.project_root=Path(__file__).resolve().parents[1]
        self.pipeline=self.project_root/"scripts"/"game_pipeline.py"

    @staticmethod
    def _response(request_id: Any,result: dict[str,Any])->dict[str,Any]:
        return {"jsonrpc":"2.0","id":request_id,"result":result}

    @staticmethod
    def _error(request_id: Any,code: int,message: str)->dict[str,Any]:
        return {"jsonrpc":"2.0","id":request_id,"error":{"code":code,"message":message}}

    def handle(self,message: Any)->dict[str,Any]|None:
        if not isinstance(message,dict) or message.get("jsonrpc")!="2.0":
            return self._error(None,-32600,"Invalid JSON-RPC request")
        method=message.get("method")
        if not isinstance(method,str): return self._error(message.get("id"),-32600,"Missing method")
        request_id=message.get("id")
        notification="id" not in message
        if method=="notifications/initialized":
            self.initialized=True
            return None
        if method in ("notifications/cancelled",): return None
        if method=="ping": return self._response(request_id,{}) if not notification else None
        if method=="initialize":
            params=message.get("params",{})
            if not isinstance(params,dict): return self._error(request_id,-32602,"initialize params must be an object")
            return self._response(request_id,{"protocolVersion":PROTOCOL_VERSION,
                "capabilities":{"tools":{"listChanged":False}},"serverInfo":SERVER_INFO,
                "instructions":"Jarvis task queue plus a Godot 4.8 and Blender game pipeline. Engine operations are fixed allowlisted commands; no arbitrary shell or caller-selected filesystem paths."})
        if method=="tools/list":
            if not isinstance(message.get("params",{}),dict): return self._error(request_id,-32602,"tools/list params must be an object")
            return self._response(request_id,{"tools":self._tool_definitions()})
        if method=="tools/call":
            if notification: return None
            params=message.get("params",{})
            if not isinstance(params,dict): return self._error(request_id,-32602,"tools/call params must be an object")
            name=params.get("name")
            if not isinstance(name,str) or not name: return self._error(request_id,-32602,"tools/call name must be a non-empty string")
            try: result=self._call_tool(name,params.get("arguments",{}))
            except (QueueError,ValueError,TypeError,RuntimeError) as exc:
                result={"content":[{"type":"text","text":str(exc)}],"isError":True}
            return self._response(request_id,result)
        if method.startswith("notifications/") or notification: return None
        return self._error(request_id,-32601,f"Method not found: {method}")

    @staticmethod
    def _tool_definitions()->list[dict[str,Any]]:
        empty={"type":"object","properties":{},"additionalProperties":False}
        return [
            {"name":"submit_task","description":"Add work to the shared Jarvis SQLite task queue.","inputSchema":{"type":"object","properties":{"title":{"type":"string","minLength":1,"maxLength":200},"payload":{"type":"object","default":{}},"dedupe_key":{"type":"string","maxLength":200}},"required":["title"],"additionalProperties":False}},
            {"name":"list_tasks","description":"List the latest Jarvis queue tasks.","inputSchema":empty},
            {"name":"get_task","description":"Get one task by ID, including status and result.","inputSchema":{"type":"object","properties":{"task_id":{"type":"string","minLength":1,"maxLength":80}},"required":["task_id"],"additionalProperties":False}},
            {"name":"cancel_task","description":"Cancel a queued or leased task.","inputSchema":{"type":"object","properties":{"task_id":{"type":"string","minLength":1,"maxLength":80},"reason":{"type":"string","minLength":1,"maxLength":2000}},"required":["task_id","reason"],"additionalProperties":False}},
            {"name":"godot_doctor","description":"Detect Godot 4.8, Blender, the Godot project, and asset readiness.","inputSchema":empty},
            {"name":"godot_generate_assets","description":"Run Blender's deterministic city generator and export GLB for Godot.","inputSchema":empty},
            {"name":"godot_import_assets","description":"Import generated GLB assets into the Godot project.","inputSchema":empty},
            {"name":"godot_validate","description":"Run the Godot headless editor validation pass.","inputSchema":empty},
            {"name":"godot_smoke_test","description":"Run a bounded headless Godot gameplay startup test.","inputSchema":empty},
            {"name":"godot_inspect","description":"Inspect the Godot project and persist a machine-readable report.","inputSchema":empty},
            {"name":"godot_read_inspection","description":"Read the latest Godot project inspection report.","inputSchema":empty},
            {"name":"godot_get_preview","description":"Return the latest Blender city preview image.","inputSchema":empty},
            {"name":"godot_read_manifest","description":"Read the generated GLB asset manifest.","inputSchema":empty},
            {"name":"godot_launch","description":"Launch the fixed Jarvis Godot project on this Linux desktop.","inputSchema":empty},
            {"name":"godot_status","description":"Check whether the managed Jarvis Godot desktop process is running.","inputSchema":empty},
            {"name":"godot_stop","description":"Gracefully stop the managed Jarvis Godot desktop process.","inputSchema":empty},
            {"name":"godot_capture_window","description":"Capture the active Linux window as a PNG image.","inputSchema":empty},
            {"name":"godot_read_runtime_log","description":"Read the bounded tail of the managed Godot runtime log.","inputSchema":empty},
        ]

    def _pipeline_command(self,name: str,arguments: dict[str,Any])->dict[str,Any]:
        commands={"godot_doctor":("doctor",60),"godot_generate_assets":("generate-assets",1200),
            "godot_import_assets":("import-assets",900),"godot_validate":("validate",900),
            "godot_smoke_test":("run",180),"godot_inspect":("inspect",900)}
        if name not in commands: raise ValueError("Unknown Godot operation")
        if arguments: raise ValueError(f"{name} takes no arguments")
        command,timeout=commands[name]
        if not self.pipeline.is_file(): raise ValueError("Godot game pipeline is missing")
        try:
            completed=subprocess.run([sys.executable,str(self.pipeline),command],
                cwd=self.project_root,env={**os.environ,"PYTHONUNBUFFERED":"1"},
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                text=True,encoding="utf-8",errors="replace",timeout=timeout,check=False)
        except subprocess.TimeoutExpired as exc: raise ValueError(f"{command} timed out after {timeout} seconds") from exc
        except OSError as exc: raise ValueError(f"Could not start {command}: {exc}") from exc
        payload={"operation":command,"success":completed.returncode==0,
            "return_code":completed.returncode,"log":(completed.stdout or "")[-24000:]}
        return {"content":[{"type":"text","text":_json_text(payload)}],"isError":completed.returncode!=0}

    def _read_json(self,name: str,relative: str,limit: int)->dict[str,Any]:
        if name not in ("godot_read_inspection","godot_read_manifest"): raise ValueError("Unknown report")
        path=(self.project_root/relative).resolve()
        allowed=(self.project_root/"game"/"Godot").resolve()
        if allowed not in path.parents or not path.is_file(): raise ValueError(f"{name} report not found")
        if path.stat().st_size>limit: raise ValueError("Report exceeds size limit")
        data=json.loads(path.read_text(encoding="utf-8"))
        return {"content":[{"type":"text","text":_json_text(data)}]}

    def _read_image(self,name: str,relative: str)->dict[str,Any]:
        if name!="godot_get_preview": raise ValueError("Unknown image operation")
        path=(self.project_root/relative).resolve()
        allowed=(self.project_root/"game"/"Godot").resolve()
        if allowed not in path.parents or not path.is_file(): raise ValueError("Godot city preview not found; run godot_generate_assets first")
        if path.stat().st_size>10_000_000: raise ValueError("Preview exceeds 10 MB limit")
        encoded=base64.b64encode(path.read_bytes()).decode("ascii")
        return {"content":[{"type":"image","data":encoded,"mimeType":"image/png"}]}

    def _runtime(self):
        from orchestration.godot_runtime import GodotRuntime
        return GodotRuntime(self.project_root)

    def _call_tool(self,name: Any,arguments: Any)->dict[str,Any]:
        if not isinstance(arguments,dict): raise ValueError("Tool arguments must be a JSON object")
        if name in {"godot_doctor","godot_generate_assets","godot_import_assets","godot_validate","godot_smoke_test","godot_inspect"}:
            return self._pipeline_command(name,arguments)
        if name in {"godot_launch","godot_status","godot_stop","godot_capture_window","godot_read_runtime_log"}:
            if arguments: raise ValueError(f"{name} takes no arguments")
            runtime=self._runtime()
            if name=="godot_launch": data=runtime.launch()
            elif name=="godot_status": data=runtime.status()
            elif name=="godot_stop": data=runtime.stop()
            elif name=="godot_read_runtime_log": data={"log":runtime.read_log()}
            else:
                encoded=base64.b64encode(runtime.capture_active_window()).decode("ascii")
                return {"content":[{"type":"image","data":encoded,"mimeType":"image/png"}]}
            return {"content":[{"type":"text","text":_json_text(data)}]}
        if name=="godot_read_inspection":
            if arguments: raise ValueError("godot_read_inspection takes no arguments")
            return self._read_json(name,"game/Godot/artifacts/godot_inspection.json",2_000_000)
        if name=="godot_read_manifest":
            if arguments: raise ValueError("godot_read_manifest takes no arguments")
            return self._read_json(name,"game/Godot/assets/generated/asset_manifest.json",1_000_000)
        if name=="godot_get_preview":
            if arguments: raise ValueError("godot_get_preview takes no arguments")
            return self._read_image(name,"game/Godot/artifacts/Jarvis_City_Preview.png")
        if name=="submit_task":
            if set(arguments)-{"title","payload","dedupe_key"}: raise ValueError("Unexpected submit_task argument")
            title=arguments.get("title"); payload=arguments.get("payload",{}); dedupe=arguments.get("dedupe_key")
            if not isinstance(title,str) or not title.strip() or len(title)>200: raise ValueError("title must contain 1–200 characters")
            if not isinstance(payload,dict): raise ValueError("payload must be a JSON object")
            if len(_json_text(payload).encode("utf-8"))>MAX_PAYLOAD_BYTES: raise ValueError("payload exceeds 40 KB")
            if dedupe is not None and not isinstance(dedupe,str): raise ValueError("dedupe_key must be text")
            task_id=self.queue.enqueue(title,payload,dedupe_key=dedupe)
            return {"content":[{"type":"text","text":_json_text({"task_id":task_id,"status":"queued"})}]}
        if name=="list_tasks":
            if arguments: raise ValueError("list_tasks takes no arguments")
            tasks=list(reversed(self.queue.list_tasks()[-MAX_LIST_ITEMS:]))
            return {"content":[{"type":"text","text":_json_text(tasks)}]}
        if name=="get_task":
            if set(arguments)!={"task_id"}: raise ValueError("get_task requires only task_id")
            task_id=arguments.get("task_id")
            if not isinstance(task_id,str) or not task_id.strip() or len(task_id)>80: raise ValueError("task_id must contain 1–80 characters")
            task=self.queue.get_task(task_id)
            if task is None: raise ValueError("Task not found")
            return {"content":[{"type":"text","text":_json_text(task)}]}
        if name=="cancel_task":
            if set(arguments)!={"task_id","reason"}: raise ValueError("cancel_task requires only task_id and reason")
            task_id,reason=arguments.get("task_id"),arguments.get("reason")
            if not isinstance(task_id,str) or not task_id.strip() or len(task_id)>80: raise ValueError("task_id must contain 1–80 characters")
            if not isinstance(reason,str) or not reason.strip() or len(reason)>2000: raise ValueError("reason must contain 1–2000 characters")
            self.queue.cancel(task_id,"mcp_client",reason)
            return {"content":[{"type":"text","text":_json_text({"task_id":task_id,"status":"cancelled"})}]}
        raise ValueError(f"Unknown tool: {name}")

def serve(server: JarvisMCPServer,stdin: Any=sys.stdin,stdout: Any=sys.stdout)->int:
    while True:
        raw=stdin.buffer.readline(MAX_LINE_BYTES+1) if hasattr(stdin,"buffer") else stdin.readline(MAX_LINE_BYTES+1)
        if not raw: return 0
        if len(raw)>MAX_LINE_BYTES:
            if hasattr(stdin,"buffer"):
                while raw and not raw.endswith(b"\n"): raw=stdin.buffer.readline(MAX_LINE_BYTES+1)
            else:
                while raw and not raw.endswith("\n"): raw=stdin.readline(MAX_LINE_BYTES+1)
            response=server._error(None,-32700,"Message exceeds maximum size")
        else:
            try:
                message=json.loads(raw,parse_float=_finite_float,parse_constant=_reject_json_constant)
                response=server.handle(message)
            except (json.JSONDecodeError,UnicodeDecodeError,ValueError):
                response=server._error(None,-32700,"Parse error")
        if response is not None:
            stdout.write(_json_text(response)+"\n"); stdout.flush()

def main(argv: list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",default="orchestration/local_tasks.sqlite3")
    args=parser.parse_args(argv)
    queue=LocalTaskQueue(args.db)
    return serve(JarvisMCPServer(queue))

if __name__=="__main__": raise SystemExit(main())
