# Linux Godot desktop bridge

Jarvis's local MCP server can launch and manage the Godot 4.8 project on the
same Linux desktop where the MCP server runs. This is a local capability; it
does not by itself connect a remote ChatGPT web session to the computer.

## MCP tools

- `godot_launch`: launch the fixed `game/Godot` project with detected Godot 4.8.
- `godot_status`: check the managed process using Linux `/proc` identity.
- `godot_stop`: send SIGTERM only after verifying the executable and project.
  It never force-kills a process.
- `godot_capture_window`: capture only the active window using
  `gnome-screenshot`, `xfce4-screenshooter`, or `scrot`.
- `godot_read_runtime_log`: read a bounded tail of the game log.

Runtime state and logs are stored in `~/.local/state/jarvis/`. The MCP server
must run as the same Linux user and inside the same graphical login session as
Godot. A display server is required for screenshots. Focus the Godot game
window before requesting a capture.

## Setup

From the Jarvis repository root:

```bash
git pull origin main
python3 -m pip install -r requirements.txt
godot --version
```

Jarvis currently pins Godot 4.8. If it is not on PATH:

```bash
export GODOT_EXECUTABLE="$HOME/path/to/Godot_v4.8-stable_linux.x86_64"
```

Start the MCP server in the same Linux session:

```bash
python3 -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3
```

Configure a local MCP-compatible client to launch that command with the Jarvis
repository as its working directory. Example configuration shape:

```json
{
  "mcpServers": {
    "jarvis-godot": {
      "command": "python3",
      "args": ["-m", "orchestration.mcp_server", "--db", "orchestration/local_tasks.sqlite3"],
      "cwd": "/absolute/path/to/Jarvis"
    }
  }
}
```

The exact configuration location depends on the MCP client. Keep stdio local.

## Verification

After connecting a local MCP client, call `godot_status`, `godot_launch`,
`godot_read_runtime_log`, and `godot_capture_window`. Focus the Godot game
window before capture. The screenshot tool returns PNG image bytes. Existing
`godot_validate` and `godot_smoke_test` remain separate headless checks.

## Connection boundary

A local stdio MCP server is reachable only by a client configured on the same
Linux environment. It does not create a connection from ChatGPT web to the
device. Remote access requires a supported remote MCP client and a separately
secured tunnel/endpoint; never expose the local HTTP server directly to the
public internet. Until this ChatGPT session has an authorized connection to
the local MCP server, these desktop tools must be invoked by a connected local
MCP client or by the user.
