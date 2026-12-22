# Jarvis Godot MCP Bridge

## Purpose

`orchestration/mcp_server.py` exposes the shared SQLite task queue and the
Godot 4.8 game factory over MCP stdio. It uses Python's standard library and
invokes only fixed, bounded pipeline operations. It does not expose arbitrary
shell commands or caller-selected file paths.

## Start

From the Jarvis repository root:

    python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3

Configure an MCP-compatible local client to launch that command. Keep the
worker and MCP server pointed at the same database. A queued task is not
completed work; start the worker separately when queue processing is needed.

## Tools

Queue:
- `submit_task`, `list_tasks`, `get_task`, `cancel_task`

Godot game factory:
- `godot_doctor` — detect Godot 4.8, Blender, project files, and readiness.
- `godot_generate_assets` — run Blender and export the modular city as GLB.
- `godot_import_assets` — ask Godot to import generated GLB resources.
- `godot_validate` — load the project in the headless editor.
- `godot_smoke_test` — run a bounded headless scene startup test.
- `godot_inspect` — write a machine-readable project inspection report.
- `godot_read_inspection`, `godot_read_manifest`, `godot_get_preview` —
  retrieve reports, manifests, and the Blender preview image.
- `godot_launch`, `godot_status`, `godot_stop` — manage the fixed Godot project
  on the local Linux desktop.
- `godot_capture_window`, `godot_read_runtime_log` — capture the active game
  window and retrieve its bounded runtime log. See
  [Linux desktop bridge details](GODOT_DESKTOP_BRIDGE.md).

## Godot setup

Install Godot 4.8 standard and Blender. Set `GODOT_EXECUTABLE` and
`BLENDER_EXECUTABLE` if the programs are not on PATH. See
[the Godot pipeline guide](../game/GODOT_PIPELINE.md).

## Security and deployment boundary

The stdio bridge is intended for a trusted local MCP client. It is not a public
network service. For a remote-compatible stateless transport, use the
loopback-only authenticated HTTP wrapper:

    python -m orchestration.mcp_http_server --db orchestration/local_tasks.sqlite3 --host 127.0.0.1 --port 8765

Set a private random `JARVIS_MCP_TOKEN`. The HTTP listener rejects non-loopback
binds, browser Origin requests, invalid Host values, oversized bodies, and
unauthenticated requests. Put a private authenticated TLS tunnel in front if
remote access is needed. Do not expose plain HTTP directly to the internet.

## Verification limits

A successful doctor command only detects installed tools and files. Headless
validation and smoke tests detect some project/script/resource failures; they
do not prove visual quality, gameplay completeness, or performance. A 60 FPS
target must be measured on the actual development machine.
