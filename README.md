# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist agent roles, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Honest status:** The repository foundation and agent registry are being established. The 500 entries are registered role identities, not 500 active AI processes. A UE 5.9 C++ starter project now exists under `game/Unreal/`; no Unreal Editor compile, playable build, gameplay test, simulation, or performance result is claimed until evidence is recorded.

## First release milestone

Jarvis V1 is **The First Awakening**: a deliberately limited, local-first AI task workshop—not the completion of the long-term vision. Its release scope, demonstration workflow, verification gates, and explicit non-goals are defined in [V1_RELEASE_PLAN.md](V1_RELEASE_PLAN.md). V1 is only ready to tag after the documented real-model and MCP end-to-end checks have recorded evidence.

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Game factory execution plan

**Production engine selected: Unreal Engine 5 (UE5).** The current browser-based contender packages remain idea prototypes; they are not UE5 projects. See [ENGINE_DECISION.md](ENGINE_DECISION.md) for the decision and implementation boundaries, and [GAME_FACTORY_PLAN.md](GAME_FACTORY_PLAN.md) for the independent proposal competition, cross-specialist teams, prototype testing, evidence-based scoring, integration process, performance gates, and immediate execution sequence.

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
- `game/Unreal/` — UE 5.9 C++ production project starter.
- `game/contenders/` — separate browser-based studio prototypes and review artifacts.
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

The registry defines 500 specialist identities across ten studios. Jarvis now activates a bounded five-person team for each studio cycle: four specialists receive separate model-backed queue tasks, then the studio lead synthesizes their contributions after all four outputs exist. The same free local Ollama model executes these tasks sequentially on the GitHub runner; these are separate specialist work assignments, not 500 simultaneous model processes.

After all ten contender packages pass the current checks, each studio lead reviews the next studio in a ring. Ten independent peer-review artifacts are written into the target contender folders. These reviews inspect submitted files; they do not claim human playtesting or game execution.

See [AGENT_WORKFORCE.md](AGENT_WORKFORCE.md) for task flow, artifacts, activity states, and honest limitations. Per-agent activity is recorded in each studio's `WORKFORCE_STATUS.json`; cross-studio review activity is recorded in `game/contenders/workforce/PEER_REVIEW_ACTIVITY.json`.

The workflow remains bounded by GitHub Actions runner time and free-plan usage. No paid model API or paid hosting is introduced. Do not scale to 500 simultaneous model calls by default.

## Current status

- [x] Repository and access verified.
- [x] Factory architecture and operating rules documented.
- [x] 500 specialist identities registered.
- [x] Offline validation and CI checks added.
- [x] Free-first local Ollama worker committed; runs on a GitHub-hosted runner.
- [x] Four specialist tasks and one studio-lead synthesis are wired into each studio cycle.
- [x] Ten independent lead-to-lead peer reviews are wired after the first round.
- [x] Peer-review and team-lead feedback is applied through a bounded revision round with package, JavaScript, Chromium, and repeatable browser-input checks.
- [x] Evidence-labelled provisional AI scorecards and weighted comparisons are generated without treating missing human or hardware evidence as verified.
- [x] Per-agent activity snapshots are recorded during worker execution.
- [x] Evidence-driven game factory competition plan documented.
- [x] Unreal Engine 5.9 selected and C++ project scaffold added.
- [ ] UE 5.9 Editor project generation, C++ compilation, and launch verified.
- [ ] Playable vertical slice built and tested.
- [ ] Human playtests, deeper game-specific simulation, and final human comparative judging completed.
- [ ] Performance baseline measured on declared hardware.

See [VISION.md](VISION.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [orchestration/README.md](orchestration/README.md).
