# Jarvis V1 local worker

## What it does

The V1 worker consumes tasks from a local SQLite queue, sends the task and any explicitly selected project context to a local Ollama model, validates the model's structured artifact package, and writes the validated files into the configured workspace.

The worker does not execute generated code, launch a game engine, run shell commands, browse the internet, write to GitHub, deploy services, or provide unrestricted desktop access.

## Requirements

- Python 3.10 or newer
- SQLite (included with Python)
- Ollama installed and running locally
- A model already pulled into Ollama

The default model is `qwen2.5-coder:1.5b`. It is a modest starting point, not a guarantee of high-quality results. Larger models may produce better results but need more memory and compute. Select a model appropriate for your hardware.

## First run

From the repository root:

```bash
ollama pull qwen2.5-coder:1.5b
python -m orchestration.doctor
python orchestration/ai_worker.py --watch --max-tasks 0 --worker-id jarvis-1
```

In a second terminal, submit a task:

```bash
python orchestration/local_queue.py add "Write a concise project overview" --payload '{"context_files":["README.md","ARCHITECTURE.md"]}'
python orchestration/local_queue.py list
python -m scripts.health_check
```

Use `--model MODEL_NAME` to select another installed Ollama model, `--ollama-url URL` to select another local Ollama endpoint, and `--timeout SECONDS` to adjust the bounded inference timeout. The same values can be supplied through `OLLAMA_MODEL` and `OLLAMA_URL` environment variables.

## Optional Claude provider

Claude is available only when explicitly selected; the default `auto` mode remains local Ollama and never silently sends prompts to a hosted provider. To opt in, configure `ANTHROPIC_API_KEY` in the worker process environment and run:

```bash
ANTHROPIC_API_KEY=<your-key> python orchestration/ai_worker.py --provider anthropic --model <anthropic-model-id> --watch --max-tasks 0
```

Use the current model ID supported by your Anthropic account. The API key is read from the environment and is not stored in the SQLite queue or repository. Hosted Anthropic API usage may incur charges and is billed separately from a Claude chat subscription. Never put the key in a task payload, project file, prompt, or commit. No Claude request is made until `--provider anthropic` is explicitly selected.

## Real-model acceptance

With Ollama running and the selected model installed, run:

```bash
python -m scripts.v1_acceptance
```

This checks the actual local model and the MCP stdio-to-worker-to-result path using temporary data. It does not run a game engine, conduct a human playtest, benchmark performance, or deploy anything.

## Tests

```bash
python -m unittest discover -s tests -v
```

CI uses fake model responses for repeatability. Passing CI does not prove that Ollama is installed or that a real-model acceptance run has passed on your machine.

## Optional environment example

`.env.example` is a reference only; the worker does not automatically load dotenv files. Export the variables in your shell or pass the matching command-line options. Never commit real credentials or secrets.

## Operational boundaries

- Each worker process handles one task at a time.
- Queue leases and bounded retries protect against abandoned tasks and transient failures.
- Explicit project context is limited, path-checked, and treated as untrusted reference material.
- When default project context is used, the worker retrieves relevant excerpts from curated shared memory with bounded local BM25 lexical search. Explicit `context_files` overrides disable retrieval by default; set `include_shared_memory: true` to opt in. Retrieved memory is read-only, capped at 6 KB of prompt context, and treated as untrusted reference material.
- Output files are validated before writing; generated code is not executed.
- 500 specialist registry entries are role definitions, not 500 simultaneous model processes.
- Local inference avoids hosted per-token fees but still consumes hardware resources, storage, and electricity.
- The MCP server is a local stdio process. Do not expose it directly to an untrusted network.
