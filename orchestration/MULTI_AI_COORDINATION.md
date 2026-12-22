# Multi-AI Development Coordination

## Status and scope

The first coordination layer adds isolated Git worktrees and an exclusive
file-scope ledger. It does **not** yet launch Claude or ChatGPT, call hosted
model APIs, merge branches, or claim that external agents are connected.
The existing local Ollama worker and MCP queue remain unchanged.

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

This provider adapter gives Jarvis a Claude inference path for queued artifact
tasks. It does not, by itself, launch Claude Code as a filesystem-editing agent
or connect the Claude desktop/chat app to the MCP bridge. Returned artifacts
remain subject to Jarvis validation and are not automatically applied to
repository worktrees.

For any future Claude Code CLI adapter, keep the same boundaries: opt-in
configuration, credentials read only from the user's local authenticated
environment, per-task model/timeout/token/spend limits, no access beyond the
assigned worktree, structured artifact output, and provider-independent task
records.

## Integration gate

A branch is eligible for integration only when:
- its assignment is active and scope validation passes;
- its diff is reviewed by a different agent or human;
- relevant unit, static, and project checks pass;
- conflicts are resolved explicitly;
- the final merge is performed by the integration owner.

Never automatically merge an agent branch into `main`.
