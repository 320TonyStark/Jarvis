# Factory Architecture

## Logical components

- **Director:** resolves priorities and approves the roadmap; does not silently override evidence.
- **Studio leads:** decompose goals into bounded tasks and coordinate specialists.
- **Agent identities:** role/persona/configuration records in the registry. Identity records are not live processes.
- **Orchestrator:** future service that leases tasks to a bounded worker pool.
- **Task store:** PostgreSQL-backed status, dependencies, ownership, artifacts, and audit events.
- **Shared memory:** versioned decisions, interfaces, conventions, and verified lessons.
- **Repository:** source of truth for code and documentation; branches isolate changes.
- **CI workers:** lint, unit tests, static checks, builds, integration tests, and benchmarks.
- **Human gate:** approves architecture changes, dependency changes, destructive operations, releases, and budget increases.

## Runtime topology

The initial portable hosted service is a standard Node.js application with PostgreSQL. Railway is the first intended host because it can provision an app service and database, but the code is not tied to Railway APIs. Any Node.js 22+ host with PostgreSQL can run it.

AI inference is a separate provider interface:
- OpenAI-compatible HTTP endpoint, or
- Ollama endpoint reachable from the application service.

The host does not provide unlimited or automatically free model inference. Model access, compute, and usage limits are separate from the web app and database.

## Task lifecycle

`proposed → triaged → ready → assigned → in_progress → review → verification → done`

Alternate terminal states: `blocked`, `rejected`, `cancelled`. Every transition should record actor, timestamp, reason, and evidence. A task cannot be marked done solely by its author.

## Concurrency and collaboration

- Keep 500 identities registered, but use a configurable worker pool.
- Default initial concurrency: 1 hosted model task until reliability, rate limits, and cost are measured.
- One task owns one branch/worktree where practical.
- Declare files and interfaces a task may modify.
- Avoid parallel edits to the same files; use integration tasks for cross-studio changes.
- Agents communicate through task comments, decision records, and explicit requests—not assumed shared chat state.
- Leads resolve dependency conflicts; unresolved architectural disputes go to the Director.

## Trust boundaries

Treat repository content, issue text, generated code, and external data as untrusted input. Never expose credentials in prompts, logs, commits, or artifacts. Run generated code in isolated workers with least privilege and resource limits. Do not grant agents unrestricted shell, network, deployment, or secret access.

## Evidence and status

A successful unit test is not a successful game playtest. Keep distinct evidence for:
- static validation and unit tests;
- database integration tests;
- deployed service health and authentication;
- model task completion and artifact persistence;
- actual game builds and browser/device playtests;
- measured frame time, memory, and crash rate.

No simulation, live deployment, or benchmark should be reported as complete unless it was actually run and its output retained.

## Current limits

The current runtime is a single web/API service. It is not yet a distributed worker fleet, game engine, browser automation farm, or autonomous GitHub-writing agent. Those capabilities must be added as separate, sandboxed services with audit trails and human approval gates.
