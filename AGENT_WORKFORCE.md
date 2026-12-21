# Jarvis specialist workforce

## What is activated

Each studio cycle activates five real model-backed tasks from that studio's 50 registered identities:

1. Four specialists each receive a separate queued task and produce a separate contribution file under `game/contenders/<studio>/collaboration/`.
2. The studio lead is not started until all four contributions exist. The lead reads those contributions and creates `TEAM_DECISION.md`, recording accepted, deferred, and rejected recommendations.
3. `WORKFORCE_STATUS.json` records each activated identity, its role, phase, queue state, attempts, and task ID. While a model request is leased, a lightweight monitor refreshes the file so the active identity is visible.

This is a bounded sequential workforce: five actual model requests per studio cycle, not 50 concurrent workers per studio or 500 simultaneous agents. The remaining registered identities remain available for future role expansion. The same free local Ollama model is used; no paid API is added.

## Cross-studio communication

After all ten contender packages pass the current checks, each studio lead reviews the next studio in a ring. This produces ten independent lead-to-lead reviews. Each review reads the target's concept, design, README, and test plan, then writes an evidence-based `PEER_REVIEW.md` into the target contender folder. The reviewer must mark the first line `REVIEW STATUS: COMPLETED`; the runner checks this marker before reporting success.

These are AI file reviews, not human playtests and not proof that the reviewer executed the game. They are designed to identify strengths, risks, unclear claims, and concrete improvements.

## Running locally

The studio workflow is called by GitHub Actions after the main contender passes its current validation:

```bash
python scripts/run_studio_team.py --studio art --db /tmp/jarvis-art-team.sqlite3 --workspace game/contenders --ollama-url http://127.0.0.1:11434 --model qwen2.5-coder:7b
```

After all ten studios have valid packages:

```bash
python scripts/run_peer_reviews.py --db /tmp/jarvis-peer-reviews.sqlite3 --workspace game/contenders --ollama-url http://127.0.0.1:11434 --model qwen2.5-coder:7b
```

Both scripts use the existing SQLite queue and Ollama worker. They do not execute generated game code or grant agents shell access.

## Activity records

- `game/contenders/<studio>/WORKFORCE_STATUS.json`: studio specialists and lead.
- `game/contenders/workforce/PEER_REVIEW_ACTIVITY.json`: cross-studio reviewers.

Queue states are translated to `waiting`, `working`, `finished`, and `needs_attention`. Activity records are snapshots updated during model calls; they are not a permanent always-on daemon. GitHub Actions is still bounded by runner time and free-plan usage limits.

## What is still not done

- The specialist contributions and lead decisions are separate artifacts; they do not yet automatically patch the contender's game code.
- The peer-review round writes recommendations; a revision agent has not yet applied them to game code.
- The workflow has not yet run broad gameplay simulations or human playtests.
- The 500 registered identities are not 500 simultaneous model processes.
