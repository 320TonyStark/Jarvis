# Cross-System Interfaces

## I-001 — Shared local task queue
- Status: accepted
- Contract: the MCP stdio server, local worker, and optional HTTP control API must point to the same SQLite database to observe and process the same tasks.
- Queue lifecycle: tasks move through queued, leased, completed, failed, or cancelled states. Leases are owned by a worker and expire unless renewed.
- Evidence: `orchestration/local_queue.py`, `orchestration/README.md`, and queue regression tests.

## I-002 — MCP is a local stdio queue bridge
- Status: accepted
- Contract: MCP exposes submit, list, get, and cancel operations over newline-delimited JSON-RPC stdio. Submission only queues work; a separately running worker must process it.
- Limits: task payloads are bounded to 40 KB and list responses to 100 tasks.
- Evidence: `orchestration/mcp_server.py`, `orchestration/MCP_SERVER.md`, and `tests/test_mcp_server.py`.

## I-003 — Worker output is an artifact package, never executable authority
- Status: accepted
- Contract: a worker response is a JSON object containing a summary and 1–12 relative-path files. Each file is limited to 40 KB and the complete package to 120 KB before generated status records.
- Safety boundary: generated code is stored as artifacts; the worker does not execute it or grant the model shell, GitHub, or unrestricted filesystem access.
- Evidence: `orchestration/ai_worker.py` and `tests/test_ai_worker.py`.

## I-004 — Desktop and local inference remain loopback-only by default
- Status: accepted
- Contract: Jarvis Desktop binds to loopback and uses local Ollama. The optional HTTP control API requires a bearer token of at least 32 characters and rejects non-loopback binding unless explicitly configured for a protected TLS-proxy deployment.
- Evidence: `desktop/server.py`, `orchestration/remote_api.py`, and their tests.
