# Shared Project Memory

This directory stores durable, reviewable project knowledge. Keep entries factual, dated, and scoped.

## Files

- `DECISIONS.md`: accepted architecture/product decisions and rationale.
- `INTERFACES.md`: cross-system contracts and schemas.
- `LESSONS.md`: verified lessons from bugs, tests, and playtests.\n\nJarvis retrieves relevant sections from these three allowlisted files using a small, deterministic BM25 text search. Retrieval is read-only, local-only, capped at 24 KB of source files and 6 KB of prompt context, and disabled when a task supplies an explicit `context_files` list unless `include_shared_memory: true` is set.

## Rules

Separate facts, hypotheses, and proposals. Link evidence where available. Supersede outdated decisions rather than silently rewriting history. Do not store credentials, secrets, personal data, or raw private conversations here.
