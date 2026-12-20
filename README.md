# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist role identities, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Honest status:** The repository foundation and 500 role identities exist. They are not 500 active AI processes. The portable Node.js runtime and PostgreSQL-backed task service are being built and tested. No agent pool, playable game, simulation, or performance result is claimed without reproducible evidence.

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Studios

Direction, Engineering, Worldbuilding, Art, Gameplay, AI, Audio, Economy, QA, and Performance. Each studio contains 50 registered identities in `agents/registry/agents.json`.

## Repository map

- `VISION.md` — product principles and definition of quality.
- `ARCHITECTURE.md` — factory architecture and execution boundaries.
- `agents/` — registry and role definitions.
- `orchestration/` — coordination protocol, persistent local queue, and local model worker.
- `server/` — portable Node.js web/API runtime and validation.
- `db/schema.sql` — PostgreSQL schema, applied automatically at startup.
- `public/` — browser dashboard.
- `shared-memory/` — durable decisions, facts, and lessons.
- `game/` — game project integration point.
- `testing/` — quality gates and verification policy.
- `.github/workflows/` — automated repository and runtime checks.

## Portable hosted runtime

Jarvis no longer depends on Cloudflare. The web app and API run as a standard Node.js service, with PostgreSQL for persistent tasks and artifacts. The deployment target is Railway initially, but the app is portable to any host that supports Node.js 22+ and PostgreSQL.

See [HOSTING.md](HOSTING.md) for setup, required environment variables, and the AI-provider options.

## AI provider choices

- **OpenAI-compatible API:** configure `AI_BASE_URL`, `AI_MODEL`, and a private `AI_API_KEY`. Provider use may cost money.
- **Ollama:** configure `AI_PROVIDER=ollama` and `AI_BASE_URL` to a reachable Ollama service. The model itself must run somewhere with sufficient compute; a hosted app does not make inference free.
- No API key or model is bundled in the repository. Never commit credentials or paste them into chat.

## Local development

Requirements: Node.js 22+, PostgreSQL, and Python 3.10+ for the original repository checks.

```bash
npm install
npm test
npm start
```

Set `DATABASE_URL` and a private `ADMIN_PASSWORD` (at least 16 characters) before starting the server. For AI task execution, configure an AI provider as described in [HOSTING.md](HOSTING.md).

Run the original foundation checks:

```bash
python scripts/validate_project.py
python -m unittest discover -s tests -v
```

## Honest execution boundaries

- 500 registered identities are not 500 active model agents.
- The Node runtime is a task dashboard and one-task-at-a-time AI execution endpoint, not yet a distributed 500-agent orchestrator.
- Generated project files are validated and stored, but are not automatically executed, built, browser-playtested, or committed to GitHub.
- Hosting, database, and model-provider quotas or charges depend on the selected provider and account.
- Use separate least-privilege credentials, human approval for deployment and destructive actions, and sandbox generated code before execution.

## Current milestones

- [x] 500 specialist identities registered across ten studios.
- [x] Repository validation and CI foundation.
- [x] Durable local queue and free-first local Ollama worker prototype.
- [x] Portable Node.js API, PostgreSQL schema, and artifact validation foundation.
- [ ] Verify Node runtime CI and PostgreSQL integration tests.
- [ ] Connect the hosting project and managed PostgreSQL service.
- [ ] Configure an AI inference provider.
- [ ] Deploy and verify live health, authentication, task creation, AI run, and artifact retrieval.
- [ ] Build, execute, and browser-test a real game contender.
