# Free-first local AI worker

## Default: local model, no API key

Jarvis uses Ollama's local HTTP interface by default. The queue and worker
client use only Python's standard library; no hosted API key or paid service is
required for local inference.

1. Install Ollama from https://ollama.com/ and start it.
2. Download a model that fits your computer. A coding-oriented starting point
   is `qwen2.5-coder:7b`; smaller models may be needed on machines with limited
   memory. Model download uses disk space and local inference uses RAM/compute,
   but does not require per-request API charges.
3. From the repository root, create and activate a Python virtual environment.
4. Install core requirements: `pip install -r requirements.txt`
5. Pull the model: `ollama pull qwen2.5-coder:7b`
6. Queue a task and start one worker:

```bash
python orchestration/local_queue.py add "Design the first playable prototype" --payload '{"team":"engineering"}'
python orchestration/ai_worker.py
python orchestration/local_queue.py list
```

Keep one worker listening:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0
```

Set `OLLAMA_MODEL` to a model already downloaded locally, or pass
`--model MODEL_NAME`. Set `OLLAMA_URL` for a different local address.
Use `--timeout` to change the bounded request timeout.

## Optional hosted backend

The paid OpenAI backend is optional and never selected by default:

```bash
pip install -r requirements-openai.txt
export OPENAI_API_KEY="configured-locally-never-commit"
python orchestration/ai_worker.py --backend openai --model MODEL_NAME
```

API access is separate from a ChatGPT subscription and may cost money. Never
put API keys in chat, GitHub, source files, or screenshots.

## Current boundaries

- One worker process handles one task at a time.
- The model has no shell, file editing, GitHub write, deployment, or game-engine
  tools. It produces task output; it cannot silently modify project files.
- SQLite provides durable tasks, worker leases, and bounded retries.
- Local model quality and speed depend on the model and available hardware.
- 500 role definitions are not 500 simultaneously running AI agents.
- Local inference avoids hosted per-token fees, but requires suitable hardware,
  storage, and electricity. Compute is not unlimited or literally costless.

## Runtime safety policy

The worker checks task metadata before calling the model. Its only permitted
worker capability is bounded artifact writing. Unknown operations, requests
for shell/network/GitHub/secret capabilities, and protected operations such as
deployment, release, dependency changes, permission changes, destructive
operations, and concurrency increases are rejected and marked failed without
calling the model. A task cannot self-approve these operations by adding an
approval field to its payload. The worker itself has no implementation for
performing them.

This is a local capability boundary, not an identity-backed approval system.
Do not expose the local MCP stdio process to untrusted clients.

## Real local Ollama smoke test

After starting Ollama and pulling the selected model, run this opt-in check
from the repository root:

```bash
python -m scripts.ollama_smoke_test --model qwen2.5-coder:7b
```

It creates a temporary SQLite queue and artifact folder, sends one small task
to the local model, and verifies the completed result plus required file. It
does not use a hosted model API and removes its temporary data afterward.
GitHub CI uses fake backends; it cannot prove that Ollama is installed or that
your machine has enough memory for the selected model.

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

Worker tests use a fake backend and mocked HTTP response. They do not download
a model or contact a paid API.
