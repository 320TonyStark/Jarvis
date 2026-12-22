# Multi-AI Development Coordination

## Status and scope

The coordination layer adds isolated Git worktrees, exclusive file-scope
reservations, a shared assignment board, scoped file read/write tools, and
bounded diff review through MCP. Jarvis also includes an explicitly opt-in
Anthropic Claude inference provider for queued artifact tasks. It does not
launch Claude Code as an autonomous shell process or merge branches
automatically. External MCP clients connect after their local configuration
is set up as described in `MCP_SERVER.md`.

## Safety model

1. Each agent/task receives a dedicated Git branch and worktree.
2. An SQLite assignment ledger reserves explicit repository-relative path roots.
3. Active assignments with overlapping path roots are rejected.
4. Wildcard scopes are disallowed; assign concrete directories or files.
5. Agents can read/write only explicit reserved paths through MCP tools; the
   bridge rejects traversal, symbolic links, duplicate paths, and oversized batches.
6. Before review, validate the changed-file list against the assignment's scope.
7. Agents never merge to `main`. Integration is a separate human/reviewer action.
8. Keep credentials in each provider's local secret store or environment. Never
   put API keys in task payloads, repository files, logs, or shared memory.

The ownership ledger is a coordination guard, not a security sandbox. An agent
with unrestricted filesystem access can still modify files outside its scope.
For real isolation, launch each agent only inside its assigned worktree and
grant it no write access to the primary checkout.

## Commands

From the repository root:

```bash
# Agent A owns the gameplay systems directory.
python -m orchestration.multi_agent create \
  --agent claude --task vehicle-ai-001 \
  --paths game/Unreal/Source

# Agent B may work concurrently only in a non-overlapping directory.
python -m orchestration.multi_agent create \
  --agent chatgpt --task qa-tests-001 \
  --paths tests

# Check whether an agent changed anything outside its declared scope.
python -m orchestration.multi_agent validate --task vehicle-ai-001

# Release the reservation after review/integration is complete.
python -m orchestration.multi_agent release --task vehicle-ai-001
```

Each worktree lives under `.jarvis/worktrees/<agent>-<task>`; its branch is
`agents/<agent>/<task>`. The helper does not merge or delete worktrees.

## Shared task-board workflow

1. The coordinator calls `list_agent_workspaces` to inspect active reservations.
2. It creates one workspace per agent with disjoint explicit paths.
3. Each agent uses `list_agent_workspace_files`, `read_agent_workspace_file`, and
   `write_agent_workspace_files` against only its assigned task ID.
4. The agent checks `get_agent_workspace_diff` and
   `validate_agent_workspace` before handing off.
5. A different agent reviews the diff and file contents, reports findings, and
   requests changes when needed.
6. The integration owner runs the repository test suite, resolves conflicts,
   and performs any eventual merge outside these MCP tools.
7. Release the reservation only after the branch is integrated or discarded.

The workspace board is shared through the SQLite database. It records task IDs,
agent labels, branches, paths, base commits, status, and creation time; it does
not expose file contents. Agent labels are coordination metadata, not
cryptographic identities. Any client with access to the local MCP server can
call tools for a known task ID, so do not expose this stdio server to untrusted
clients.

## Recommended agent roles

- **Coordinator / architect:** decomposes requests, defines interfaces and
  acceptance criteria, assigns disjoint scopes, resolves design disagreements.
- **Claude:** independent implementation or adversarial code review.
- **ChatGPT:** architecture, implementation, integration review, test planning.
- **Jarvis/Ollama workers:** bounded parallel research, test-plan generation,
  documentation, and isolated artifact proposals.

Roles are defaults, not authority. Every contribution receives an independent
review and automated checks before it is considered for integration.

## Claude provider and agent connection

An opt-in Anthropic Messages API adapter is now included in the worker's
provider router. It is disabled by default: `auto` and `local` still use
Ollama, and no hosted request is made unless the operator explicitly selects
`--provider anthropic`. Configure `ANTHROPIC_API_KEY` in the worker process
environment and pass an Anthropic model ID with `--model`. API usage can incur
charges and is billed separately from a Claude chat subscription. Never place
the key in task data, prompts, logs, or repository files.

This provider adapter gives Jarvis a Claude inference path for queued
artifact tasks. Separately, Claude Desktop or Claude Code can connect directly
to the local MCP server and use its scoped workspace tools to read and write
code in assigned worktrees. These are two different connection paths:
- **Claude MCP client:** uses the user's existing Claude client authentication
  and calls local Jarvis tools; no Anthropic API key is required for MCP itself.
- **Jarvis Anthropic provider:** uses `ANTHROPIC_API_KEY` for hosted inference
  and may incur API charges.

Neither path gives an agent unrestricted shell access through the Jarvis MCP
server. MCP file writes remain scoped, bounded, uncommitted, and subject to
independent review and CI. The optional provider has a fixed response-token
cap and request timeout; account-level spend controls remain the operator's
responsibility.

## Integration gate

A branch is eligible for integration only when:
- its assignment is active and scope validation passes;
- its diff is reviewed by a different agent or human;
- relevant unit, static, and project checks pass;
- conflicts are resolved explicitly;
- the final merge is performed by the integration owner.

Never automatically merge an agent branch into `main`.
