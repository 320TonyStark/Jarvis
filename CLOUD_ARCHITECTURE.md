# $0 Cloud Architecture — Decision Record

## Decision

Do not deploy a remote worker or remote MCP endpoint as part of this change.
The currently verified $0 architecture is a **local-first worker with a durable
local SQLite queue**, plus GitHub Actions for bounded validation and repository
automation. This is not an always-on cloud service.

## Why

- The model worker currently calls Ollama on the machine that runs it. GitHub
  Actions runners do not provide a persistent Ollama service or durable local
  disk between unrelated runs.
- A remote MCP endpoint would need authenticated network transport, durable
  shared state, and a worker host. The existing MCP server is stdio-only and
  must not be exposed directly to the internet.
- Free cloud plans have quotas and service constraints. They cannot guarantee
  unlimited inference, continuous execution, or a permanent worker.
- The Cloudflare GitHub integration has reported failed builds with deployment
  state "Not deployed". No deployment is claimed or assumed here.

## Current $0 operating shape

1. Run Ollama and the Jarvis worker on a computer the operator controls.
2. Keep the SQLite database and artifact workspace on durable storage on that
   same host; back up the database and workspace together.
3. Connect an MCP client to python -m orchestration.mcp_server over local
   stdio, using the same database path as the worker.
4. Use GitHub Actions for tests, validation, and manually triggered bounded
   jobs only. Do not treat runner storage as persistent state.
5. Run python -m scripts.health_check --db orchestration/local_tasks.sqlite3
   to inspect queue health.

## Cloud option assessment

| Option | Suitable role | Limitation |
| --- | --- | --- |
| GitHub Actions free quota | CI and bounded manual tasks | Ephemeral runners; finite minutes; not always-on |
| Cloudflare Workers/D1 free quotas | Possible future lightweight control plane | Not a persistent Ollama host; quotas and runtime limits; deployment not verified |
| Local Ollama host | Model inference and worker | Requires an available computer, storage, and electricity |
| Paid VPS/hosted model | Could support continuous cloud execution | Excluded by the $0 policy |

## Security boundary

- Never expose the stdio MCP process directly as a network service.
- A future remote MCP service must add authenticated transport, authorization,
  rate limits, request-size limits, audit logging, and secret management before
  it is considered.
- No secrets belong in task payloads, generated artifacts, logs, or Git.
- The current worker only writes validated artifact files. It does not execute
  generated code, run shell commands, deploy, change permissions, or write GitHub.
- Protected operations are denied by the runtime policy gate in this worker.
  A separate trusted operator and separately authorized workflow would be
  required to perform them.

## Exit criteria before any cloud deployment

- Select an explicitly approved provider and verify current free-tier limits.
- Demonstrate durable state across independent runs and worker restarts.
- Implement authenticated remote MCP and least-privilege authorization.
- Run integration, recovery, and security tests against the actual deployment.
- Confirm no billing or paid resources are enabled.

**Status: design documented; no cloud service deployed; no paid service provisioned.**
