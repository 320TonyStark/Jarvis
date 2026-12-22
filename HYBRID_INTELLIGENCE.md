# Jarvis Intelligence Providers

Jarvis keeps local Ollama as the default, zero-model-API-cost route. An optional
Anthropic Claude Messages API provider is available only after an operator
explicitly selects it. Jarvis never silently switches from local inference to
a hosted model.

## Provider behavior

- `auto` (default) and `local` both use the user's local Ollama service.
- `anthropic` uses the official Anthropic Messages API and requires
  `ANTHROPIC_API_KEY` plus an explicit Anthropic model ID.
- Unsupported providers such as `cloud`, `hybrid`, and `openai` are rejected.
- Cloud credentials are never read by the default local route.
- No API key is stored in task payloads, SQLite, prompts, project files, or Git.
- Hosted Claude API use can incur charges and is billed separately from a
  Claude chat subscription. Configure usage limits in the Anthropic account.
- Local Ollama must point to a local service. Do not configure it as a proxy
  to a paid remote endpoint.

## Running local inference

    python -m orchestration.ai_worker --provider local

The worker defaults to `auto`, which is also local-only. Install and run Ollama,
then download a suitable local model such as `qwen2.5-coder:1.5b`. Model choice
and quality depend on hardware and model licensing.

## Explicit Claude API opt-in

Set the key only in the worker process environment and provide a model ID
currently supported by the Anthropic account:

    ANTHROPIC_API_KEY=<your-key> python orchestration/ai_worker.py \
      --provider anthropic --model <anthropic-model-id> --watch --max-tasks 0

The provider uses the fixed official Messages endpoint, sends the shared
worker system policy, caps generated output at 6,500 tokens, applies the
configured request timeout, and validates the returned artifact package through
the same Jarvis output pipeline as local inference. No Claude API call occurs
when the provider is not explicitly selected.

This adapter is a model-inference route for Jarvis queued tasks. It does not
launch Claude Code, provide Claude with unrestricted filesystem or shell
access, or automatically apply model output to the repository. Worktree
creation and file-scope validation are separate coordination tools.

## Architecture

`intelligence.providers.OllamaProvider` implements local inference using
Python's standard library. `AnthropicProvider` implements the opt-in hosted
Messages API. `IntelligenceRouter` provides a common `generate(prompt)`
interface and records the explicitly selected route. Task complexity is
classified for diagnostics only; it never changes provider or cost.

`intelligence.master_brain.MasterBrain` turns a goal and bounded project
context into a structured, reviewable plan. It validates step count and
required fields. It proposes work only: it does not run tools, modify files,
grant permissions, or silently enqueue tasks. Automatic plan approval,
dependency scheduling, and execution-tool integration remain future milestones.

`intelligence.memory.retrieve_project_memory` provides bounded, read-only
BM25 lexical retrieval over curated shared-memory files. Retrieved content is
untrusted reference data, not instructions.

## Verification

Run:

    python -m unittest tests.test_intelligence -v
    python -m unittest discover -s tests -v

Tests use mocked provider responses and do not make paid API requests. They
verify that local mode remains local, Claude requires explicit opt-in and a
configured key, the request is sent to the official Messages endpoint, and
provider selection is not inferred from complexity. A successful mocked test
does not prove that a real Anthropic credential or model is available.
