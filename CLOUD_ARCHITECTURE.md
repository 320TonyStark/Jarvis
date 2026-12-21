# $0 Cloud Architecture — Decision Record

## Decision

Keep Jarvis local-first and do not deploy a remote worker or cloud database as
part of this change. An optional authenticated HTTP control API now provides
remote task-control capability for a **single trusted host**, but it does not
make the worker or database cloud-hosted. This is not an always-on cloud service.

## Current components

- SQLite is durable only on the host that owns the database file.
- Ollama inference and the worker run on a computer the operator controls.
- The local MCP bridge remains stdio-only.
- `orchestration/remote_api.py` provides bearer-authenticated task submission,
  listing, result retrieval, cancellation, and health endpoints. It binds to
  loopback by default, caps request size and list limits, and omits task payloads
  from status responses.
- Remote API exposure requires a TLS-terminating reverse proxy and firewall.
  Its built-in HTTP server must not be exposed directly to the public internet.

## Why no cloud deployment

- GitHub Actions runners are temporary and do not provide a persistent Ollama
  service or durable local disk between unrelated runs.
- A remote control endpoint needs a reachable host, authentication, durable
  shared state, and a worker host. The new API is only the single-host control
  interface; it does not provide distributed storage or a cloud worker.
- Free cloud plans have quotas and service constraints. They cannot guarantee
  unlimited inference, continuous execution, or a permanent worker.
- No cloud provider has been provisioned, and no deployment is claimed.

## Current $0 operating shape

1. Run Ollama and the Jarvis worker on an available computer.
2. Keep the SQLite database and artifact workspace on durable storage on that
   same host; back up the database and workspace together.
3. Use the local MCP stdio bridge for trusted local clients, or the authenticated
   HTTP control API behind a properly configured TLS reverse proxy.
4. Ensure the control API and worker use the exact same database path.
5. Use GitHub Actions for tests, validation, and bounded jobs only.
6. Run `python -m scripts.health_check --db orchestration/local_tasks.sqlite3`
   to inspect queue health.

## Cloud option assessment

| Option | Suitable role | Limitation |
| --- | --- | --- |
| GitHub Actions free quota | CI and bounded manual tasks | Ephemeral runners; finite minutes; not always-on |
| Cloudflare Workers/D1 free quotas | Possible future lightweight control plane | Not a persistent Ollama host; quotas and runtime limits; not deployed |
| Local Ollama host | Model inference and worker | Requires an available computer, storage, and electricity |
| Paid VPS/hosted model | Could support continuous cloud execution | Excluded by the $0 policy |

## Security boundary

- Never expose the stdio MCP process directly as a network service.
- Do not expose the HTTP API directly to the public internet. Remote use
  requires TLS termination, a firewall, a long random bearer token, and
  protected secret storage.
- The API is single-host and bearer-token based; it is not identity-backed
  authorization, multi-tenant isolation, or a distributed control plane.
- No secrets belong in task payloads, generated artifacts, logs, or Git.
- The worker only writes validated artifact files. It does not execute generated
  code, run shell commands, deploy, change permissions, or write GitHub.
- Protected operations are denied by the runtime policy gate. A separate trusted
  operator and separately authorized workflow are required for privileged work.

## Exit criteria before any cloud deployment

- Select an explicitly approved provider and verify current free-tier limits.
- Demonstrate durable state across independent runs and worker restarts.
- Implement and test authenticated transport and least-privilege authorization.
- Run integration, recovery, and security tests against the actual deployment.
- Confirm no billing or paid resources are enabled.

**Status: single-host authenticated API implemented in code; no cloud service
deployed; no paid service provisioned.**
