# Orchestration Protocol

The future orchestrator turns the registry into scheduled work. Until a runner is installed, this document is a specification—not a claim that agents are executing.

## Scheduling

1. Director records a prioritized objective.
2. Studio lead decomposes it into tasks with acceptance criteria.
3. Orchestrator checks dependencies, permissions, file ownership, and worker capacity.
4. A worker receives a task packet containing relevant context only.
5. Worker creates a branch, implements, and reports evidence.
6. Independent reviewer critiques the change.
7. QA/CI verifies acceptance criteria.
8. Integrator merges only after required gates pass.
9. Lessons and decisions are added to shared memory.

## Worker contract

Input: task ID, role, scope, permitted tools, relevant files, constraints, acceptance criteria, and deadline/budget.

Output: status, summary, changed paths, commit/PR reference, tests actually executed, evidence, risks, and follow-up tasks.

## Scheduling safeguards

- Bounded concurrency and per-task time/token budgets.
- Idempotent task leasing with lease expiry.
- Retry only transient failures; cap retries.
- Detect duplicate/conflicting file ownership.
- Human approval for protected actions.
- Record prompt/config version and model/provider for reproducibility.
- Never let workers modify the registry or orchestration policy without review.
