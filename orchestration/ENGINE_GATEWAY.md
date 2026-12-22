# Jarvis Direct Engine MCP Gateway

This adds a direct, permission-bounded MCP interface to the local Unreal/Blender
workspace. It complements (and does not replace) `orchestration/mcp_server.py`,
which remains the task-queue bridge.

## What it exposes

- `engine_status`: executable discovery, UE project metadata, plugin readiness and generated asset presence.
- `inspect_project`: bounded file-tree inspection of approved project directories.
- `run_pipeline`: allowlisted `doctor`, `generate-assets`, `import-assets`, and `build` operations.
- `list_artifacts` / `read_artifact`: inspect generated files and return PNG/JPG images as MCP image content.
- `render_blender_preview`: render the generated Blender city scene to a PNG preview.

There is deliberately no arbitrary shell, arbitrary Python, arbitrary file-write,
or arbitrary-path-read tool. Pipeline operations can modify project files and
consume substantial local compute; only expose the server to a client you trust.

## Option A: local MCP client (preferred when available)

The stdio transport is the simplest and safest local connection because it does
not open a network port.

Add this to the MCP configuration used by a supported local client. In the
ChatGPT desktop app, MCP servers are configured in Settings > MCP servers, or
through the shared Codex configuration file (commonly `~/.codex/config.toml`):

```toml
[mcp_servers.jarvis_engine]
command = "python"
args = ["-m", "orchestration.engine_gateway_stdio"]
cwd = "/absolute/path/to/Jarvis"
startup_timeout_sec = 10
tool_timeout_sec = 1800
enabled = true
```

Use the absolute repository path for `cwd`. On Windows, use a TOML literal
string such as `cwd = 'C:\\Jarvis'`. Restart the local MCP client and confirm
that the six `jarvis_engine` tools appear.

The desktop app and local Codex host support stdio and Streamable HTTP MCP
servers according to the current OpenAI MCP documentation. Availability of
specific ChatGPT surfaces and account/workspace permissions can vary.

## Option B: authenticated local HTTP gateway + private tunnel

Use this only when the ChatGPT client can connect to a remote MCP server and a
Secure MCP Tunnel is available to the relevant workspace.

Generate a strong token locally (do not commit it or send it in chat), then set
it as an environment variable:

- `JARVIS_MCP_TOKEN`: random secret, at least 32 characters.
- `JARVIS_MCP_HOST`: optional; must remain `127.0.0.1` (default).
- `JARVIS_MCP_PORT`: optional; default `8765`.
- `JARVIS_MCP_ALLOWED_ORIGINS`: optional comma-separated exact browser origins.
  Requests without an Origin header are allowed; requests with an Origin header
  are denied unless it is explicitly listed.

Start the service from the repository root:

```bash
python -m orchestration.engine_gateway
```

The endpoint is `http://127.0.0.1:8765/mcp`; the health check is
`http://127.0.0.1:8765/health`. Keep it bound to loopback and connect a
trusted private tunnel to that local endpoint. Do not port-forward it directly
to the public internet. Configure the remote MCP client to use the tunnel's
`/mcp` endpoint and bearer-token authentication.

The HTTP transport is stateless and accepts JSON-RPC POST requests. It caps
request bodies at 1 MB, artifact images at 12 MB and text artifacts at 256 KB.
Only the allowlisted tools above are advertised.

## First-run verification

1. Run `python -m unittest tests.test_engine_gateway tests.test_mcp_server`.
2. Start the local MCP server and use MCP Inspector or the client's tool browser
   to initialize it and list tools.
3. Call `engine_status`; confirm it reports actual local executable paths.
4. Call `run_pipeline(action="doctor")`; verify the returned exit code and log.
5. Generate assets with `run_pipeline(action="generate-assets")`.
6. Call `render_blender_preview`, then `list_artifacts` and
   `read_artifact(path="Inspection/Jarvis_Modular_City_Preview.png")`.
7. Open Unreal locally and run the import/build operations only after checking
   the target project and logs.

A returned PNG is visual evidence of the Blender scene. It is not proof that
Unreal imported the scene or that the game runs correctly. Unreal build, editor
launch, gameplay, and frame-rate claims require their own recorded tests.

## Current boundaries

- This gateway is local software; merging it into the repository does not install
  or start it on the user's computer.
- ChatGPT web custom MCP connections currently require an eligible Business or
  Enterprise/Edu workspace. A local MCP server is not directly reachable from
  ChatGPT web; use a supported local MCP client or an eligible remote connection.
- Secure MCP Tunnel availability is workspace-dependent. Do not replace it with
  an unauthenticated public tunnel.
- The gateway does not install Unreal or Blender and cannot make an unsupported
  machine run either application.
- The current project pipeline has a Blender preview path. Unreal scene
  inspection and viewport capture are a follow-on adapter; do not label a
  Blender render as an Unreal viewport screenshot.
