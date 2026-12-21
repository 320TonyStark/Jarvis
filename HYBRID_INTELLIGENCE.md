# Jarvis Free-Only Intelligence

Jarvis's intelligence runtime is deliberately 100% free of paid APIs, subscriptions, and hosted inference. Every model request from the worker is sent only to the local Ollama service selected by the user. Jarvis does not contain an OpenAI API adapter or any cloud inference route.

## Provider guarantee

- auto (default) and local both use local Ollama.
- hybrid and cloud are rejected with a clear free-only error.
- Environment variables such as JARVIS_CLOUD_API_KEY, JARVIS_CLOUD_BASE_URL, and JARVIS_CLOUD_MODEL are ignored and never read by the intelligence runtime.
- There is no API key field, no cloud fallback, no remote model endpoint, no token billing, and no hidden cloud request.
- Ollama must point to a local service. Do not configure it to proxy requests to a paid remote service.
- Local inference has no model API charge, but still uses device resources, electricity, and storage. Downloading models requires internet and available disk space.

## Architecture

intelligence.providers.OllamaProvider implements the model interface using Python's standard library. intelligence.router.IntelligenceRouter preserves a provider-neutral call boundary while routing every generation locally. Task complexity is classified for diagnostics only; it never changes provider or cost.

intelligence.master_brain.MasterBrain turns a goal and bounded project context into a structured, reviewable plan. It validates step count and required fields. It proposes work only: it does not run tools, modify files, grant permissions, or silently enqueue tasks. Automatic plan approval, dependency scheduling, and execution-tool integration remain future milestones.\n\n`intelligence.memory.retrieve_project_memory` provides bounded, read-only BM25 lexical retrieval over the curated `shared-memory/DECISIONS.md`, `INTERFACES.md`, and `LESSONS.md` files. Worker tasks receive relevant excerpts automatically when using default project context. An explicit `context_files` override disables memory by default; a task may opt in with `include_shared_memory: true`. Retrieval is local-only, dependency-free, capped at 24 KB of source memory and 6 KB of prompt context. It is lexical rather than embedding-based semantic search, and retrieved content remains untrusted reference data. MasterBrain's planning pass is not yet connected to this memory retriever.

## Running

    python -m orchestration.ai_worker --provider local

The worker defaults to auto, which is also local-only. Install and run Ollama, then download a suitable free model such as qwen2.5-coder:1.5b. Model choice and quality depend on the hardware and model license.

## Verification

Run python -m unittest tests.test_intelligence -v and the full repository test suite. These tests verify that complex prompts remain local, cloud credentials are ignored, paid provider modes are rejected, and planning validation works. They do not prove model quality or Chromebook runtime compatibility.
