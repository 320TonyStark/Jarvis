# Product Vision

## North star

Create a deeply playable, coherent, visually compelling game that feels like a living world rather than a collection of disconnected demos. Build in small verified increments, then expand without sacrificing stability.

## Principles

1. **Playability before feature count.** A small complete loop beats many broken systems.
2. **Cohesion.** World, controls, art, AI, audio, and progression must reinforce one another.
3. **Evidence over claims.** Every acceptance claim links to a test, screenshot, recording, benchmark, or reproducible manual procedure.
4. **Readable architecture.** Prefer modular systems, clear ownership, and documented interfaces.
5. **Performance is a design constraint.** Profile before optimizing; preserve visual quality where possible.
6. **Accessibility and usability.** Controls, feedback, settings, and onboarding must be understandable.
7. **Safety and age-appropriate design.** Avoid gratuitous graphic content and unsafe real-world instruction. Fictional conflict, if any, must remain non-instructional.
8. **Incremental delivery.** Integrate continuously; keep the default branch usable.

## Development phases

### Phase 0 — Foundation
Repository conventions, agent registry, task lifecycle, CI, test strategy, and runtime decision.

### Phase 1 — Technical prototype
Choose the engine and target platform; implement a controllable player, camera, one representative environment, save/load if needed, and a repeatable build.

### Phase 2 — Vertical slice
One polished district/level and a complete gameplay loop with representative NPCs, interaction, audio, UI, and progression.

### Phase 3 — World expansion
Expand content only after the vertical slice meets stability, usability, and performance gates.

### Phase 4 — Alpha and beta
Content completeness, regression, accessibility, balance, optimization, and external playtests.

### Phase 5 — Release readiness
Platform-specific packaging, clean-install checks, save migration, crash review, performance report, and release sign-off.

## Definition of done

A feature is done only when its behavior matches acceptance criteria, implementation is reviewed, relevant automated tests pass, manual verification is recorded where automation is insufficient, performance impact is understood, and documentation is updated.
