# Decision Log

## D-001 — Use Jarvis as the single project repository
- Status: accepted
- Decision: the factory and future game source live in this repository.
- Rationale: one source of truth and one collaboration surface.
- Consequence: keep factory infrastructure separated from game code by directory and ownership rules.

## D-002 — Register 500 identities; schedule bounded concurrency
- Status: accepted
- Decision: maintain 500 specialist role identities but run only a configurable worker pool.
- Rationale: controllable cost, rate limits, quality, and integration complexity.
- Consequence: registration must never be reported as active execution.
