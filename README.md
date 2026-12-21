# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist agent roles, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Honest status:** The repository foundation and agent registry are being established. The 500 entries are registered role identities, not 500 active AI processes. No agent execution, game build, simulation, or performance result is claimed until a real runner and game project are connected and evidence is recorded.

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Game factory execution plan

See [GAME_FACTORY_PLAN.md](GAME_FACTORY_PLAN.md) for the independent proposal competition, cross-specialist teams, prototype testing, evidence-based scoring, integration process, performance gates, and immediate execution sequence.

See [STATUS.txt](STATUS.txt) for Jarvis's current activity in simple English, and [LIVE_STATUS.md](LIVE_STATUS.md) for how status updates work and what they do (and do not) prove.

## Studios

| Studio | Responsibility |
|---|---|
| Direction | Vision, product decisions, scope, acceptance criteria |
| Engineering | Architecture, systems, tools, integration |
| Worldbuilding | World layout, environments, missions, narrative |
| Art | Visual direction, assets, animation, lighting, interface |
| Gameplay | Player controls, vehicles, activities, progression |
| AI | NPC behavior, navigation, crowds, simulation |
| Audio | Sound, ambience, music direction, mixing |
| Economy | Jobs, rewards, shops, balancing |
| QA | Test plans, regression, bug triage, release verification |
| Performance | Profiling, frame time, memory, rendering optimization |

Each studio contains 50 registered identities in `agents/registry/agents.json`.

## Repository map

- `VISION.md` — product principles and definition of quality.
- `GAME_FACTORY_PLAN.md` — competition and delivery process.
- `ARCHITECTURE.md` — factory architecture and execution boundaries.
- `CONTRIBUTING.md` — task, code, review, and merge rules.
- `agents/` — registry and role definitions.
- `orchestration/` — coordination protocol, persistent local queue, and first local model-backed worker (`orchestration/AI_WORKER.md`).
- `shared-memory/` — durable decisions, facts, and lessons.
- `game/` — game project integration point.
- `testing/` — quality gates and verification policy.
- `benchmarks/` — performance targets and measurement policy.
- `scripts/validate_project.py` — offline structural validation.
- `.github/workflows/validate.yml` — automated repository checks.

## Getting started

Requirements: Python 3.10+.

```bash
python scripts/validate_project.py
python -m unittest discover -s tests -v
```

These checks validate repository structure and registry consistency. They do not launch AI agents or test a game engine.

## Agent execution model

The registry defines 500 identities. A future runner should schedule a configurable number of concurrent workers, enforce per-agent permissions, and record every run. Do not launch 500 simultaneous model calls by default. Start with a small worker pool, measure reliability and cost, then scale.

Required runtime integrations before autonomous development:
1. Model provider credentials and policy controls.
2. Persistent task queue and database.
3. Shared repository worktrees/branches and conflict handling.
4. Sandboxed build and test workers.
5. Artifact storage, logs, metrics, and audit trail.
6. Human approval for risky, destructive, expensive, or release actions.

## Current status

- [x] Repository and access verified.
- [x] Factory architecture and operating rules documented.
- [x] 500 specialist identities registered.
- [x] Offline validation and CI checks added.
- [x] Free-first local Ollama worker committed; requires a local model download and launch.
- [x] Evidence-driven game factory competition plan documented.
- [ ] Game engine/project source integrated.
- [ ] Playable vertical slice built and tested.
- [ ] Performance baseline measured on declared hardware.

See [VISION.md](VISION.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [orchestration/README.md](orchestration/README.md).
