# Free-only local AI worker

## Only supported inference path: local Ollama

The worker uses Ollama's local HTTP interface. It has no hosted API mode, API-key option, or paid-provider integration. The queue and worker client use only Python's standard library.

1. Install Ollama from https://ollama.com/ and start it on hardware already available to the project.
2. Download a model that fits your computer. A coding-oriented starting point is `qwen2.5-coder:7b`; smaller models may be needed on machines with limited memory. Model download uses disk space and local inference uses RAM/compute.
3. From the repository root, create and activate a Python virtual environment.
4. Install core requirements: `pip install -r requirements.txt`
5. Pull the model: `ollama pull qwen2.5-coder:7b`
6. Seed the ten independent contender tasks and start one worker:

```bash
python orchestration/swarm_coordinator.py seed
python orchestration/ai_worker.py --max-tasks 1
python orchestration/swarm_coordinator.py status
```

Keep one worker listening:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0
```

Set `OLLAMA_MODEL` to a model already downloaded locally, or pass `--model MODEL_NAME`. Set `OLLAMA_URL` for a different local address. Use `--timeout` to change the bounded request timeout.

## Lease and retry behavior

- The queue grants a time-limited lease to one worker.
- While inference is running, the worker renews its lease periodically.
- A worker whose lease expires or is reassigned cannot settle the task.
- Failed tasks are retried once; the next failure becomes terminal.
- The worker requires a validated JSON package, then writes its files under `game/contenders/<studio-id>/` (or a task-specific folder). It never executes generated code or grants the model shell, GitHub write, deployment, or game-engine tools.

## Cost boundary

- No hosted model API is supported by this worker.
- Do not rent GPUs, servers, or other compute to run the model.
- Do not attach billing or use expiring credits.
- Local inference is permitted only on hardware already owned/available to the project.
- Local inference is not cloud hosting, and its performance depends on local hardware.
- The scheduler creates ten independent queued studio tasks; one local worker processes them sequentially unless additional local workers are deliberately started.
- 500 role definitions are not 500 simultaneously running AI agents.

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

Worker tests use a fake backend and mocked HTTP response. They do not download a model or contact any hosted API.
