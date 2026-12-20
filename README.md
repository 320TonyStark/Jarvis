# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist role identities, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Binding requirement: 100% free.** The total cash cost to build, test, and operate Jarvis must remain exactly $0. No paid hosting, databases, compute, AI APIs, trials that convert to paid, surprise overages, or billing-enabled services. See [FREE_ONLY.md](FREE_ONLY.md). If a capability cannot be delivered for $0, it stays blocked until a verified free solution exists.

> **Honest status:** The repository foundation and 500 role identities exist. They are not 500 active AI processes. The portable Node.js runtime and PostgreSQL-backed task service are being built and tested. No agent pool, playable game, simulation, or performance result is claimed without reproducible evidence.

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Studios

Direction, Engineering, Worldbuilding, Art, Gameplay, AI, Audio, Economy, QA, and Performance. Each studio contains 50 registered identities in `agents/registry/agents.json`.

## Repository map

- `VISION.md` — product principles and definition of quality.
- `ARCHITECTURE.md` — factory architecture and execution boundaries.
- `FREE_ONLY.md` — binding $0 budget and operating rules.
- `agents/` — registry and role definitions.
- `orchestration/` — ten-studio contender scheduler, persistent local queue, and local model worker.
- `server/` — portable Node.js web/API runtime and validation.
- `db/schema.sql` — PostgreSQL schema, applied automatically at startup.
- `public/` — browser dashboard.
- `shared-memory/` — durable decisions, facts, and lessons.
- `game/` — game project integration point.
- `testing/` — quality gates and verification policy.
- `.github/workflows/` — automated repository and runtime checks.

## Runtime and hosting status

Jarvis has a portable Node.js runtime and PostgreSQL persistence foundation. **There is currently no approved cloud deployment.** Railway was explored, but its project is intentionally empty; do not provision services there. A hosted app, database, storage, domain, or model endpoint is acceptable only if the complete required service can be verified to cost $0 with no automatic billing or overages.

See [HOSTING.md](HOSTING.md) for the current no-cost deployment gate and local development notes.

## AI inference choices

- **Local Ollama only:** both the local worker and Node.js runtime reject hosted inference. The runtime accepts only Ollama on loopback (`localhost`/`127.0.0.1`/`::1`). It must run on hardware already available to the project.
- **Hosted inference is disabled in code.** Paid APIs, remote model endpoints, and metered inference are prohibited. A ChatGPT subscription does not include API credits.
- Never commit credentials or paste passwords, API keys, or other secrets into chat.

## Local development

Requirements: Node.js 22+, PostgreSQL, and Python 3.10+ for the original repository checks. Use already-available free software and hardware; do not buy a service or subscription to satisfy these requirements.

```bash
npm install
npm test
npm start
```

Set `DATABASE_URL` and a private `ADMIN_PASSWORD` (at least 16 characters) before starting the server. For AI task execution, run Ollama on the same machine as Jarvis. The API enforces loopback-only inference and rejects hosted endpoints.

Start the ten independent studio contender tasks (this only queues work; it does not start agents):

```bash
python orchestration/swarm_coordinator.py seed
python orchestration/swarm_coordinator.py status
python orchestration/ai_worker.py --max-tasks 1
```

The worker requires local Ollama and writes validated source packages under `game/contenders/<studio-id>/`. It never executes generated code. See [orchestration/README.md](orchestration/README.md).

Run the original foundation checks:

```bash
python scripts/validate_project.py
python -m unittest discover -s tests -v
```

## Honest execution boundaries

- 500 registered identities are not 500 active model agents.
- The Node runtime is a task dashboard and one-task-at-a-time AI execution endpoint, not yet a distributed 500-agent orchestrator.
- Generated project files are validated and stored, but are not automatically executed, built, browser-playtested, or committed to GitHub.
- GitHub Actions are used only within verified free allowances; no paid add-ons or overages are permitted.
- The hosted runtime is not deployed. Railway currently has no services or databases provisioned.
- Use separate least-privilege credentials, human approval for deployment and destructive actions, and sandbox generated code before execution.

## Current milestones

- [x] 500 specialist identities registered across ten studios.
- [x] Repository validation and CI foundation.
- [x] Durable local queue, lease renewal, safe artifact persistence, and local Ollama worker.
- [x] Idempotent scheduler for ten independent studio contender tasks.
- [x] Portable Node.js API, PostgreSQL schema, and artifact validation foundation.
- [x] Binding $0-only operating policy documented.
- [ ] Verify Node runtime CI and PostgreSQL integration tests.
- [ ] Identify a genuinely $0 cloud host and database with no billing/overage path, or keep cloud deployment blocked.
- [x] Enforce local-only Ollama inference in both worker and API configuration.
- [ ] Build, execute, and browser-test a real game contender.
