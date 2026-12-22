# Jarvis — GAME FACTORY 500

A shared home for a high-quality game-development factory: 500 registered specialist agent roles, ten studios, explicit coordination, testable deliverables, and continuous quality improvement.

> **Honest status:** The repository foundation and agent registry are being established. The 500 entries are registered role identities, not 500 active AI processes. A UE 5.9 C++ starter project now exists under `game/Unreal/`; no Unreal Editor compile, playable build, gameplay test, simulation, or performance result is claimed until evidence is recorded.

## First release milestone

Jarvis V1 is **The First Awakening**: a deliberately limited, local-first AI task workshop—not the completion of the long-term vision. Its release scope, demonstration workflow, verification gates, and explicit non-goals are defined in [V1_RELEASE_PLAN.md](V1_RELEASE_PLAN.md). V1 is only ready to tag after the documented real-model and MCP end-to-end checks have recorded evidence. The current release-notes draft is [RELEASE_NOTES_V1.md](RELEASE_NOTES_V1.md).

## Mission

Build an ambitious, polished, playable game through disciplined collaboration. Every feature must be designed, implemented, reviewed, tested, and integrated. Quality is measured by reproducible evidence—not promises.

## Game factory execution plan

**Production engine selected: Unreal Engine 5 (UE5).** The current browser-based contender packages remain idea prototypes; they are not UE5 projects. See [ENGINE_DECISION.md](ENGINE_DECISION.md) for the decision and implementation boundaries, and [GAME_FACTORY_PLAN.md](GAME_FACTORY_PLAN.md) for the independent proposal competition, cross-specialist teams, prototype testing, evidence-based scoring, integration process, performance gates, and immediate execution sequence.

See [STATUS.txt](STATUS.txt) for Jarvis's current activity in simple English, and [LIVE_STATUS.md](LIVE_STATUS.md) for how status updates work and what they do (and do not) prove.

## Production toolchain: Unreal Engine 5.9 + Blender

Unreal Engine 5.9 is the production runtime; Blender is the 3D asset authoring tool. The browser Game Studio remains a separate fast 2D prototyping surface.

The connected local pipeline is documented in [game/Unreal/PIPELINE.md](game/Unreal/PIPELINE.md). From the repository root:

```bash
python scripts/game_pipeline.py doctor
python scripts/game_pipeline.py generate-assets
python scripts/game_pipeline.py import-assets
python scripts/game_pipeline.py build
```

It generates an editable Blender modular-city asset pack, exports FBX, imports static meshes into UE, and compiles the editor target. Blender and UE 5.9 must be installed locally; set `BLENDER_EXECUTABLE` and `UE_ROOT` (or `UNREAL_EDITOR_CMD`) when needed. Enable Unreal's Python Editor Script Plugin for the import step. No paid service or cloud build is introduced.

Code and structural tests do not prove a local export, import, compile, packaged build, gameplay test, or 60 FPS result. Those must be run and recorded on the target development machine.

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
- `AI_GAME_FACTORY_CONTENT_POLICY.md` — hard safety blocks, maturity descriptors, runtime limits, and distribution checks.
- `ARCHITECTURE.md` — factory architecture and execution boundaries.
- `CONTRIBUTING.md` — task, code, review, and merge rules.
- `agents/` — registry and role definitions.
- `intelligence/` — local Ollama default, explicitly opt-in Anthropic Claude API provider, provider router, and Master Brain planning foundation (`HYBRID_INTELLIGENCE.md`).
- `orchestration/` — coordination protocol, persistent local queue, model-backed worker, and isolated multi-agent Git worktrees (`orchestration/MULTI_AI_COORDINATION.md`). The V1 readiness check is `python -m orchestration.doctor`.
- `shared-memory/` — durable decisions, facts, and lessons.
- `game/Unreal/` — UE 5.9 C++ production project starter.
- `game/contenders/` — separate browser-based studio prototypes and review artifacts.
- `testing/` — quality gates and verification policy.
- `benchmarks/` — performance targets and measurement policy.
- `scripts/validate_project.py` — offline structural validation.
- `scripts/v1_acceptance.py` — real-model worker and MCP stdio acceptance path.
- `.github/workflows/validate.yml` — automated repository checks.

## Jarvis Desktop application

A portable x86_64 Linux AppImage and a Debian package are published on the [GitHub Releases page](https://github.com/320TonyStark/Jarvis/releases). The AppImage is a single downloadable file, but still uses the host's Python runtime and local Ollama installation; ChromeOS may require extra steps for executable permissions and FUSE. See [desktop/INSTALL.md](desktop/INSTALL.md) for accurate platform-specific instructions.

## Getting started — Jarvis V1

Jarvis V1 is a local-first task workshop. It needs Python 3.10+, SQLite (included with Python), and [Ollama](https://ollama.com/) for real model-backed work. No paid API or cloud account is required for the default local workflow. Claude API use is optional, separately billed, and never enabled automatically.

### 1. Get the project and prepare a model

Install Python and Ollama using their official installation instructions, then open a terminal in the repository root:

```bash
python -m venv .venv
```

Activate the environment:

- Linux/macOS: `source .venv/bin/activate`
- Windows PowerShell: `.venv/Scripts/Activate.ps1`

Pull the recommended small starter model:

```bash
ollama pull qwen2.5-coder:1.5b
```

The worker defaults to `qwen2.5-coder:1.5b` to keep the first run more accessible on modest hardware. Larger models may improve output quality but need more memory and compute. Model availability and speed depend on the machine.

### 2. Check readiness

```bash
python -m orchestration.doctor
```

The readiness check verifies Python, SQLite, a writable artifact workspace, the Ollama service, and the selected installed model. To check local prerequisites without contacting Ollama:

```bash
python -m orchestration.doctor --skip-ollama
```

To select another model, set `OLLAMA_MODEL` or pass `--model` to the worker.

### 3. Start the worker

In one terminal:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0 --worker-id jarvis-1
```

Keep this process running while you submit work. Stop it with Ctrl+C when finished.

### 4. Submit a task

In a second terminal, from the repository root:

```bash
python orchestration/local_queue.py add "Write a concise project overview" --payload '{"context_files":["README.md","ARCHITECTURE.md"]}'
```

The command prints a task ID. The worker claims the task, asks Ollama for a structured artifact package, validates it, and saves the files under `game/contenders/`. Check task status and results with:

```bash
python orchestration/local_queue.py list
python -m scripts.health_check
```

The worker does not execute generated code. Treat generated artifacts as proposals until you inspect and test them yourself.

### 5. Connect an MCP client (optional)

Configure your MCP-compatible client to launch this command from the Jarvis repository root:

```bash
python -m orchestration.mcp_server --db orchestration/local_tasks.sqlite3
```

Keep the worker and MCP server pointed at the same database. MCP submission queues work; the separate worker performs it. See [orchestration/MCP_SERVER.md](orchestration/MCP_SERVER.md) for details and the security boundary. This is a local stdio integration, not a public network service.

### 6. Run the real-model V1 acceptance check

With Ollama running and the selected model installed, run:

```bash
python -m scripts.v1_acceptance
```

This one-command check creates an isolated temporary database, launches the actual MCP stdio server, verifies initialization and tool discovery, submits a task through MCP, runs the local Ollama-backed worker, retrieves the completed result through MCP, and verifies the required artifact. It reports a pass only when the complete path succeeds. The temporary database and artifact folder are removed afterward.

This is a real local model test, but it is not a human playtest, game-engine build, performance benchmark, or deployment test.

### 7. Run the automated checks

```bash
python scripts/validate_project.py
python -m unittest discover -s tests -v
```

These checks use offline test doubles where appropriate. They are regression tests, not proof that your local model ran successfully or that generated games were playtested.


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


## V1 verification evidence

The first real local-model and MCP stdio acceptance run passed. The recorded model, task ID, elapsed time, CI runs, and limitations are in [V1_ACCEPTANCE_EVIDENCE.md](V1_ACCEPTANCE_EVIDENCE.md). This verifies Jarvis's local task-workshop workflow only; it does not verify a playable game, game performance, or the experimental multi-studio pipeline.


## Multi-AI collaboration (experimental)

The `feat/multi-ai-coordination` work adds exclusive file-scope reservations, per-agent Git worktrees, and MCP tools for scoped file reading, writing, and diff review. Claude can connect through a local MCP-capable client; the optional Anthropic API provider is separately billed and requires explicit opt-in. A live Claude API authentication test remains pending. See [orchestration/MULTI_AI_COORDINATION.md](orchestration/MULTI_AI_COORDINATION.md). Changes are isolated on this feature branch and are not merged into `main`.
