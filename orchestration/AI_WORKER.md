# First Live AI Worker

## What this is

`orchestration/ai_worker.py` is a real model-backed worker that claims tasks
from the local SQLite queue, sends the task to the OpenAI Responses API, and
stores the model's response as the task result.

It is deliberately limited: it cannot run shell commands, edit repository
files, install software, push commits, or launch game builds. Those permissions
will be added only behind separate review and sandboxing.

## Requirements

- Python 3.10+
- An OpenAI API project with API access
- An API key configured locally as `OPENAI_API_KEY`
- Adult help for account setup and spending limits if paid API access is used

API access is separate from a ChatGPT subscription. Never paste an API key into
ChatGPT, GitHub issues, source files, or screenshots. Never commit a real
`.env` file.

## Install

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Set credentials in the terminal session (do not put a real key in this file):

```bash
export OPENAI_API_KEY="your-key-in-your-local-terminal"
export OPENAI_MODEL="gpt-6.3-astra"
```

The model setting is configurable; use a model enabled for the API project.

## Queue and run one task

```bash
python orchestration/local_queue.py add "Draft a small playable prototype plan" --payload '{"team":"engineering","deliverable":"prototype plan"}'
python orchestration/ai_worker.py
python orchestration/local_queue.py list
```

The worker prints the task result and marks the task completed. The database
stores the response for later inspection.

## Keep one worker listening

```bash
python orchestration/ai_worker.py --watch --max-tasks 0
```

Stop it with Ctrl+C. Watch mode polls every five seconds by default. The worker
processes one task at a time and has a bounded output size and request timeout.

## Safety and cost boundaries

- One worker only; no automatic 500-worker launch.
- No shell, file-edit, GitHub-write, or deployment tools.
- Model output is stored as task data, not executed.
- Output is capped at 1,200 tokens per task.
- API usage may incur charges. Set provider spending limits before running.
- The API key stays in the local environment and is never sent in task prompts.
- Do not run watch mode unattended until the queue contents and budget controls
  have been reviewed.

## Honest status

Committing this worker makes it runnable, not already running. It becomes an
active worker only after dependencies and API credentials are configured and
the process is started on the user's computer or a configured host.
