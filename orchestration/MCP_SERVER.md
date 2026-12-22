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

For Claude Code, run this command from the Jarvis repository root:

```bash
claude mcp add --transport stdio jarvis -- python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3
```

For a local MCP client that uses a JSON server configuration, use the
equivalent command and set `PYTHONPATH` and the database path to absolute
locations. Example shape:

```json
{
  "mcpServers": {
    "jarvis": {
      "command": "python",
      "args": [
        "-m", "orchestration.mcp_server",
        "--db", "/absolute/path/to/Jarvis/orchestration/local_tasks.sqlite3"
      ],
      "env": {
        "PYTHONPATH": "/absolute/path/to/Jarvis"
      }
    }
  }
}
```

Add the same server to each local MCP-capable client. Each client may launch
its own stdio process, but all must point to the same checkout and SQLite
database to share task state and file reservations. The separate workspace
reservation ledger is stored at `.jarvis/multi_agent.sqlite3` in the checkout,
so all client processes must use the same checkout as well as the same queue
database. A hosted ChatGPT interface
must specifically support reaching the user's local MCP server; do not assume
that every hosted client can launch local stdio processes.

## Tools

- `submit_task(title, payload?, dedupe_key?)`: enqueue work and return its ID.
- `list_tasks()`: return up to the 100 newest tasks.
- `get_task(task_id)`: return the current task record, including result/error.
- `cancel_task(task_id, reason)`: cancel queued or leased work and revoke its active lease.
- `list_agent_workspaces(status?, limit?)`: inspect the shared active/released workspace board without file contents.
- `create_agent_workspace(agent_id, task_id, owned_paths, base_ref?)`: reserve exclusive paths and create a separate Git worktree/branch.
- `list_agent_workspace_files(task_id, path_prefix?, limit?)`: list file paths inside reserved scopes without exposing contents.
- `read_agent_workspace_file(task_id, path)`: read one UTF-8 file within the reserved paths.
- `write_agent_workspace_files(task_id, files)`: write up to 12 bounded UTF-8 files only within the reserved paths; changes remain uncommitted.
- `get_agent_workspace_diff(task_id)`: return the diff and path-scope validation report.
- `validate_agent_workspace(task_id)`: detect modified, staged, and untracked files outside the assignment's allowed paths.
- `release_agent_workspace(task_id)`: release the path reservation; it does not delete the worktree or merge the branch.

Each agent gets a separate branch and worktree. Overlapping active path reservations
are refused. File reads/writes are limited to explicit scopes, UTF-8 text, 40 KB
per file, 120 KB per write batch, and 12 files per batch. Symbolic-link traversal
is refused. Credential stores and Git metadata paths are blocked. Writes are atomic and remain uncommitted. No tool in this bridge
merges branches or writes to `main`.

All AI clients must connect to the same local MCP server and repository checkout
to share reservations. The MCP tools coordinate ownership and validate changes;
they are not an OS-level sandbox. An agent with broader OS filesystem access can
still bypass MCP controls, so use isolated OS accounts/containers for untrusted
agents and review all diffs before merging.

Submitting a task does not run it. Start a worker separately, using the exact
same database path, for example:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0 --worker-id jarvis-1 --db orchestration/local_tasks.sqlite3
```

The worker uses local Ollama by default; an operator may explicitly select the
Anthropic Claude API provider. It retains its existing restrictions: generated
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
