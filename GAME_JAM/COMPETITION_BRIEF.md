# The Most Epic Game of All Time — Independent Game Competition

## Non-negotiable instruction

Create a completely new game. Do not assume Crime City, do not inherit an existing genre, and do not converge on one shared concept at the start.

The phrase “the most epic game of all time” is deliberately open-ended. Each independent game team must interpret it in its own way and build a separate, playable game prototype. Explore radically different meanings of “epic,” not ten reskins of one idea.

## Competition structure

- Create 10 independent game teams, one per studio.
- Each team owns a separate concept, design document, prototype directory, test plan, and evidence report.
- Teams may not copy another team's core premise during the first concept/prototype round.
- Each team explains what “epic” means in its game and what makes the experience distinctive.
- After independent prototypes exist, teams exchange builds/designs for structured peer reviews.
- Teams compare novelty, player experience, technical feasibility, performance, strengths, and weaknesses.
- A synthesis group may recommend a winner or carefully justified hybrid, but must preserve distinctive ideas.

## Ten independent interpretations

These are prompts, not predetermined answers. Teams may challenge or replace them with stronger original concepts. Every team must still make a complete game, not just a subsystem.

1. Direction — Epic scale: player decisions reshape a vast, persistent world.
2. Engineering — Epic systems: interconnected mechanics create emergent stories.
3. Worldbuilding — Epic discovery: exploration changes the player's understanding of reality.
4. Art — Epic spectacle: unforgettable visual identity and visual storytelling.
5. Gameplay — Epic mastery: responsive controls, deep skill ceiling, satisfying challenges.
6. AI — Epic living world: characters, creatures, factions, and ecosystems act meaningfully.
7. Audio — Epic atmosphere: sound, music, silence, and spatial audio define the experience.
8. Economy — Epic civilization: building, managing, trading, cooperation, and consequences.
9. QA — Epic player freedom: multiple playstyles, systemic interactions, accessibility, expression.
10. Performance — Epic technical achievement: ambitious visuals with stability and measured budgets.

## Required deliverables from every team

1. CONCEPT.md: title, hook, genre, target experience, core loop, pillars, originality, and why it is epic.
2. DESIGN.md: player verbs, progression, world/game structure, controls, accessibility, failure/retry loop, content plan.
3. A separately runnable prototype under game/contenders/<team-id>/.
4. TEST_PLAN.md: functional, usability, accessibility, stability, and performance checks.
5. PLAYTEST_REPORT.md: actual results, environment, steps, failures, and limitations. Never invent results.
6. PEER_REVIEW.md: structured reviews from at least two other teams.
7. REVISION_LOG.md: changes made from feedback and reasons for rejecting suggestions.

## Prototype quality bar

A prototype must let a person play and understand its core loop. A concept document, static mockup, or feature list is not a playable prototype.

- Clear start, playable core loop, and end/retry/continue state.
- Readable controls and onboarding.
- Responsive input and clear feedback.
- Coherent visual/audio direction, even with placeholder assets.
- Graceful invalid-state handling and restart.
- No undocumented critical crash or progression blocker.
- README with exact run instructions and prerequisites.

## Simulation and testing

Use appropriate repeatable simulations: deterministic scenario tests, seeded procedural runs, NPC behavior tests, economy simulations, physics edge cases, state-transition tests, or scripted playthroughs.

Record build/commit, platform/OS/hardware, engine/runtime version, scenario and seed, run count/duration, expected and observed outcomes, failures/logs/reproduction steps, and frame-time/memory metrics where measurable. Label automated simulation, automated test, and human playtest separately.

## Cross-team critique

After the first playable prototypes, each team reviews at least two other prototypes. Reviewers should run/play them where possible; otherwise disclose the limitation. Reviews identify specific strengths, weaknesses, confusing moments, bugs, and improvements. Authors accept, partially accept, or reject major points with rationale, then retest. Taste must be distinguished from defects.

## Final comparison

Publish a matrix covering originality, fun, depth, clarity/accessibility, world/level design, visual/audio craft, stability, performance, replayability, and feasibility. Name category leaders, the strongest overall prototype, and the best ideas from other contenders. Explain trade-offs. Do not automatically merge the winner into a final game without presenting the evidence-backed comparison.

## Integrity rules

- Do not claim agents ran unless an actual agent runtime records their runs.
- Do not claim builds, simulations, benchmarks, or playtests passed without evidence.
- Do not fabricate screenshots, metrics, player quotes, test results, or peer reviews.
- Do not substitute design documents for playable prototypes.
- Do not merge competing games prematurely.
- Record blockers honestly and identify the smallest next step.

## Execution status

This brief defines the work; it does not mean teams have executed it. A real agent runner and game build/test environment are required before independent agent execution and simulation can be reported.