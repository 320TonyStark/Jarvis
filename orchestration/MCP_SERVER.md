# Jarvis MCP Queue Bridge

## Purpose

`orchestration/mcp_server.py` exposes the existing SQLite task queue over the
Model Context Protocol (MCP) stdio transport using only the Python standard
library. It has no third-party runtime dependency and shares the same database
as `orchestration/ai_worker.py`.

## Start the MCP server

```bash
python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3
```

Configure an MCP-compatible local client to launch that command from the Jarvis
repository root. The client must support stdio MCP servers. Do not expose this
stdio process directly to the network.

## Tools

- `submit_task(title, payload?, dedupe_key?)`: enqueue work and return its ID.
- `list_tasks()`: return up to the 100 newest tasks.
- `get_task(task_id)`: return the current task record, including result/error.
- `cancel_task(task_id, reason)`: cancel queued or leased work and revoke its active lease; completed, failed, or already-cancelled tasks cannot be cancelled.

Submitting a task does not run it. Start a worker separately, using the exact
same database path, for example:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0 --worker-id jarvis-1 --db orchestration/local_tasks.sqlite3
```

The worker uses local Ollama and retains its existing restrictions: generated
output is validated and saved as artifacts; generated code is not executed and
the worker receives no shell or GitHub access.

## Security and deployment boundary

This bridge is intended for a trusted local stdio client. It does not implement
network authentication, TLS, user identity, or remote authorization. Do not
wrap it in an unauthenticated network tunnel or expose the SQLite database.
Payloads are limited to 40 KB and task listing is capped at 100 records.

This is a local integration only. It does not make Jarvis cloud-operable,
provide shared cloud persistence, or create an always-on worker. GitHub-hosted
runners and free compute quotas remain bounded.

## Tests

```bash
python -m unittest tests.test_mcp_server -v
python -m unittest discover -s tests -v
```


## Authenticated Streamable HTTP transport

A second transport is available for compatible remote MCP clients and private
tunnel connectors. It is stateless Streamable HTTP and uses only the Python
standard library; stdio remains the default and is unchanged.

Create a long random bearer token and keep it private:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Set it as `JARVIS_MCP_TOKEN`, then start the HTTP listener:

```bash
# Linux/macOS
export JARVIS_MCP_TOKEN='paste-a-random-token-here'
python -m orchestration.mcp_http_server --db orchestration/local_tasks.sqlite3 --host 127.0.0.1 --port 8765

# Windows PowerShell
$env:JARVIS_MCP_TOKEN = 'paste-a-random-token-here'
python -m orchestration.mcp_http_server --db orchestration/local_tasks.sqlite3 --host 127.0.0.1 --port 8765
```

The endpoint is `http://127.0.0.1:8765/mcp`. It always binds to loopback;
attempts to bind a public interface are rejected. For remote use, place a
private TLS tunnel/access gateway in front of this local endpoint. Configure
that gateway to require user authentication, and pass its forwarded Host name
with `--allowed-host your-private-host.example`. The MCP bearer token remains
required behind the tunnel. Do not expose plain HTTP directly to the internet,
publish the token, or disable the gateway's access checks.

The HTTP transport requires the bearer token, rejects browser Origin requests,
validates the Host header, limits request bodies to 1 MB, rejects transfer
encoding, uses constant-time token comparison, and returns no-store responses.
It does not implement browser CORS, sessions, server-initiated notifications,
or resumable SSE; it supports stateless JSON request/response exchanges. Use
stdio when a client needs server-pushed events or session features.

## Unreal Editor inspection and visual artifacts

MCP tools now include:

- `inspect_unreal_editor` — opens the project with UnrealEditor-Cmd, inspects
  the loaded level, and writes a JSON actor inventory.
- `read_editor_inspection` — returns that inventory through MCP.
- `get_unreal_preview` — returns a captured Unreal viewport PNG as MCP image
  content.
- `get_city_preview` — returns the Blender render as MCP image content.

For a real interactive viewport image, open `game/Unreal/EpicGame.uproject`
in the Unreal Editor and run
`game/Unreal/Scripts/capture_editor_preview.py` using the Editor's Python
script execution interface. The script requests a 1280×720 high-resolution
viewport capture and saves it to
`game/Unreal/Artifacts/UnrealEditor/Unreal_Editor_Preview.png`. Then call
`get_unreal_preview` through the connected MCP client. This interactive
capture must run inside the graphical Editor; the headless inspection command
does not pretend to produce a viewport screenshot.

The JSON inspection is useful for verifying level identity and actor inventory,
but it is not a substitute for a visual review or gameplay test.
