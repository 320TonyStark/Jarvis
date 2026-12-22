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
- `cancel_task(task_id, reason)`: cancel queued or leased work and revoke its active lease.
- `create_agent_workspace(agent_id, task_id, owned_paths, base_ref?)`: reserve exclusive paths and create a separate Git worktree/branch.
- `validate_agent_workspace(task_id)`: detect modified, staged, and untracked files outside the assignment's allowed paths.
- `release_agent_workspace(task_id)`: release the path reservation; it does not delete the worktree or merge the branch.

All AI clients must connect to the same local MCP server and repository checkout to share these reservations. Each agent must then operate only inside the returned worktree path. The MCP tools coordinate ownership; they are not an OS-level sandbox.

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
