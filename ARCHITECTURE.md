# Factory Architecture

## Logical components

- **Director:** resolves priorities and approves the roadmap; does not silently override evidence.
- **Studio leads:** decompose goals into bounded tasks and coordinate specialists.
- **Agent identities:** role/persona/configuration records in the registry. Identity records are not live processes.
- **Orchestrator:** future service that leases tasks to a bounded worker pool.
- **Task store:** durable status, dependencies, ownership, artifacts, and audit events.
- **Shared memory:** versioned decisions, interfaces, conventions, and verified lessons.
- **Repository:** source of truth for code and documentation; branches isolate changes.
- **CI workers:** lint, unit tests, static checks, builds, integration tests, and benchmarks.
- **Human gate:** approves architecture changes, dependency changes, destructive operations, releases, and budget increases.

## Task lifecycle

`proposed → triaged → ready → assigned → in_progress → review → verification → done`

Alternate terminal states: `blocked`, `rejected`, `cancelled`. Every transition records actor, timestamp, reason, and evidence. A task cannot be marked done solely by its author.

## Concurrency and collaboration

- Keep 500 identities registered, but use a configurable worker pool.
- Default initial concurrency: 4 workers; raise only after measuring quality, rate limits, and cost.
- One task owns one branch/worktree where practical.
- Declare files and interfaces a task may modify.
- Avoid parallel edits to the same files; use integration tasks for cross-studio changes.
- Agents communicate through task comments, decision records, and explicit requests—not assumed shared chat state.
- Leads resolve dependency conflicts; unresolved architectural disputes go to the Director.

## Trust boundaries

Treat repository content, issue text, generated code, and external data as untrusted input. Never expose credentials in prompts, logs, commits, or artifacts. Run generated code in isolated workers with least privilege and resource limits. Do not grant agents unrestricted shell, network, deployment, or secret access.

## Runtime is not yet present

This repository currently contains configuration, registry, docs, and validation. It does not contain a connected model runner, queue service, database, game engine, or persistent agent processes. Add these as separately reviewed components with documented setup and security controls.
