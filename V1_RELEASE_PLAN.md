# Jarvis V1 — The First Awakening

## Release philosophy

Jarvis V1 is the first useful, reproducible release of the project—not the completion of its long-term vision. It should feel like an early landmark: small enough to understand and operate, real enough to demonstrate the idea, and honest about what remains experimental.

The reference is an early public build with a clear identity and room to grow. V1 is not a claim that Jarvis is a fully autonomous company, a finished game factory, or a self-operating digital assistant.

## V1 identity

**Name:** Jarvis V1 — The First Awakening  
**Product:** A local-first AI task workshop with a persistent queue, a model-backed worker, structured artifact output, and an MCP task interface.  
**Primary promise:** Give Jarvis a bounded task; he can queue it, have a configured local model work on it, save a validated result, and report its status.

## What belongs in V1

### Core release capabilities

- A persistent SQLite task queue with task IDs, statuses, leases, retries, deduplication, cancellation, and event history.
- A local Ollama-backed worker that processes queued tasks.
- Structured artifact-package generation and validation before files are saved.
- Explicit, bounded project-file context so tasks can be grounded in selected repository files.
- A local MCP stdio bridge for submitting tasks and reading task status/results.
- Read-only queue health reporting and clear operational documentation.
- Automated tests for queue, worker, context safety, MCP protocol, and core integration behavior.

### Demonstration workflow

A first-time user should be able to:

1. Install the documented prerequisites and select a supported local Ollama model.
2. Start Jarvis's worker against a chosen SQLite database.
3. Submit a small, well-scoped task through the CLI or an MCP-compatible client.
4. See the task move through queued, leased, and completed/failed states.
5. Retrieve the result and inspect the generated files.
6. Run the health check and automated test suite.

The release demonstration must pass `python -m scripts.v1_acceptance` with a real local model. This runs the MCP stdio server as a subprocess, verifies initialization and tool discovery, submits a task, processes it through Ollama, retrieves the completed result through MCP, and verifies the saved artifact. Fake-model CI tests are valuable regression checks, but they do not replace this real-model smoke test.

## Explicitly not promised by V1

- 500 simultaneously running agents. The 500 registry entries are specialist role definitions.
- Fully autonomous project planning, unrestricted delegation, or self-directed operation.
- Unrestricted shell, desktop, repository, or internet access for model workers.
- Automatic execution of generated code or automatic deployment.
- A continuously running cloud service or distributed worker fleet.
- A finished Unreal Engine game, a playable production game, or a guaranteed 60 FPS result.
- Human playtesting, production-grade security certification, or zero-defect behavior.

The ten-studio production pipeline and remote HTTP control API are advanced/experimental capabilities until their end-to-end operational requirements have been exercised and documented on a real host. They must not be marketed as turnkey V1 features merely because code and tests exist.

## V1 release gates

V1 is ready to tag only when all applicable gates have recorded evidence:

1. **Repository gate:** clean checkout; documented setup works from scratch.
2. **Automated gate:** project validation and the complete Python test suite pass on the release commit.
3. **Queue gate:** enqueue, claim, lease expiry/recovery, completion, failure, cancellation, and deduplication behave as documented.
4. **Worker gate:** a real local Ollama model completes a representative task and saves a valid, non-placeholder artifact package.
5. **Context gate:** safe project context is included when explicitly requested; traversal, symlink, sensitive-file, unsupported-file, and size-limit cases are rejected.
6. **MCP gate:** the V1 acceptance command initializes the MCP stdio server, discovers tools, submits a task, and retrieves its completed result using the same database as the worker.
7. **Documentation gate:** setup, supported hardware expectations, model selection, known limitations, troubleshooting, and safe shutdown are clear.
8. **Release gate:** version/tag, release notes, known issues, and reproducible verification evidence are published.

A gate may be marked blocked or not applicable only with a written reason. Never report an unrun check as passing.

## Release shape

- Keep V1 local-first and free-first. No paid API, subscription, cloud host, trial, or billing change is required.
- Prefer a small, stable release over adding features at the last minute.
- Preserve the existing development branch and future roadmap; V1 is a milestone, not a project reset.
- Use a release candidate before the final tag.
- Record exact model name, hardware, OS, test commands, outcomes, and known limitations for the real-model demonstration.
- Keep user data, task payloads, credentials, and generated artifacts local unless the operator explicitly chooses otherwise.

## After V1

The long-term roadmap can expand toward project-aware planning, reliable task decomposition, bounded parallel teams, contribution integration, independent QA, richer MCP workflows, and eventually a verified game-production pipeline. Each step must be earned through tests and real operational evidence.

**Definition of success:** A new user can understand what Jarvis V1 is, run it locally, give it a task, retrieve a real result, and trust the release notes about what has—and has not—been verified.
