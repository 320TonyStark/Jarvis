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

## D-003 — Enforce an absolute $0 project budget
- Status: accepted; binding
- Decision: all Jarvis development, testing, hosting, storage, inference, and operation must cost exactly $0. No paid services, paid trials, expiring credits, metered APIs, automatic overages, or surprise billing.
- Rationale: the user has explicitly stated that 100% free is a hard requirement, not a preference.
- Consequence: do not provision or deploy infrastructure or launch agent/model workloads unless the complete path is verified to remain $0 with no billing exposure. Keep Railway empty. Prefer free open-source tools and local Ollama on already-owned hardware. If no genuinely free cloud option exists, cloud operation remains blocked; do not substitute a paid option.
- Safety: never request passwords, API keys, payment details, or other secrets in chat. Any account/billing decision for this minor must involve a parent or guardian, and the $0 requirement still applies.
- Source of truth: `FREE_ONLY.md`.
