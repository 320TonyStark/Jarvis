# Hybrid Intelligence Foundation

Jarvis now has a provider-neutral inference layer and a first Master Brain planning primitive. The existing SQLite queue, specialist worker, artifact validation, and studio orchestration remain in place.

## Routing behavior

The worker accepts `--provider auto|local|hybrid|cloud` (or `JARVIS_PROVIDER`):

- `auto` is the default. Without a cloud key, it stays local. With a key, it enables bounded cloud escalation for advanced prompts.
- `local` forces local Ollama inference.
- `hybrid` requires a cloud key; advanced prompts go to cloud, while simple/standard prompts stay local.
- `cloud` requires a cloud key and routes every prompt to cloud until the request cap is reached; after that, it uses local inference.

Cloud settings are optional environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `JARVIS_CLOUD_API_KEY` | unset | Explicit opt-in credential; never stored in task payloads |
| `JARVIS_CLOUD_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible API base URL |
| `JARVIS_CLOUD_MODEL` | `gpt-4.1-mini` | Cloud model name |
| `JARVIS_CLOUD_MAX_REQUESTS` | `5` | Hard per-worker-process cap on cloud requests |
| `JARVIS_CLOUD_FALLBACK` | `true` | Use local inference if a cloud request fails |

No API key means no cloud calls. Cloud requests can incur provider charges; the request cap limits count, not dollar cost. Users must check their provider pricing and configure account-side spending limits. ChatGPT subscriptions do not provide API credits by default.

## Master Brain

`intelligence.master_brain.MasterBrain` turns a goal and bounded project context into a structured, reviewable plan. It validates step count and required fields. It proposes work only: it does not run tools, modify files, grant permissions, or silently enqueue tasks. This is the planning foundation; automatic plan approval, dependency scheduling, shared memory, and execution-tool integration remain later milestones.

## Safety and reliability boundaries

- Provider adapters use Python's standard library; no new runtime dependency is required.
- The existing worker still validates returned artifact packages before persistence.
- Cloud is not silently enabled by a missing or guessed credential.
- The cloud request counter resets when the worker process restarts; it is not a monthly billing cap.
- Local fallback preserves availability but may produce lower-quality output.
- The router's complexity classification is a transparent heuristic, not a benchmark of model capability.
- Providers are replaceable through the adapter interface; arbitrary remote endpoints should only be configured when trusted.
- Model output remains untrusted and must pass the existing artifact validation and review process.

## Running

The existing local-only command remains valid:

`python -m orchestration.ai_worker --provider local`

To enable hybrid routing, set `JARVIS_CLOUD_API_KEY` in the worker process environment, optionally set the model/base URL and request cap, then run:

`python -m orchestration.ai_worker --provider hybrid`

Never commit credentials or put them in task payloads, project context, logs, or generated artifacts.

## Verification

Run `python -m unittest tests.test_intelligence -v` and the full repository test suite. These tests use fake providers; they verify routing, request caps, fallback, and plan validation without sending paid requests. They do not certify a particular cloud model's quality or a live provider connection.
