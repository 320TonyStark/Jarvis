# Authenticated remote control API

Jarvis now has an optional, dependency-free HTTP control API for a single
trusted host. It exposes task submission, bounded status listing, task-result
retrieval, queue health, and cancellation. It does not run model inference.

## Start locally

Generate a strong random token and keep it private:

```bash
export JARVIS_CONTROL_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python -m orchestration.remote_api --db orchestration/local_tasks.sqlite3
```

The service binds to `127.0.0.1:8765` by default. Run the worker separately
against the exact same SQLite database:

```bash
python orchestration/ai_worker.py --watch --max-tasks 0
```

Use the bearer token in the `Authorization` header. Example submission:

```bash
curl -H "Authorization: Bearer $JARVIS_CONTROL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Prepare a design brief","payload":{"brief":"..."},"dedupe_key":"project:design:v1"}' \
  http://127.0.0.1:8765/v1/tasks
```

Endpoints:

- `POST /v1/tasks`: enqueue a task; accepts a 1–200 character title, JSON
  object payload, and optional 1–200 character idempotency key.
- `GET /v1/tasks?limit=50`: list at most 100 most recent tasks.
- `GET /v1/tasks/{task_id}`: retrieve status, result, and error.
- `POST /v1/tasks/{task_id}/cancel`: cancel queued or leased work with
  `{"reason":"..."}`.
- `GET /v1/health`: return the queue's payload-free health snapshot.

Task payloads and prompts are deliberately omitted from list and retrieval
responses. Request bodies are capped at 40 KiB. All endpoints require bearer
authentication; the token must contain at least 32 characters. The API uses
constant-time token comparison, JSON-only request bodies, bounded list sizes,
and no permissive CORS policy.

## Remote exposure requirements

**Do not expose this server directly to the public internet.** The built-in
server uses plain HTTP and is intended for loopback use or a private network.
For remote access, bind only on a protected host, require `--allow-remote`,
and place a correctly configured TLS-terminating reverse proxy and network
firewall in front of it. Keep the token in the host's secret environment, rotate
it if exposed, and never put it in task payloads, source control, or logs.
Do not disable TLS verification in clients.

Example remote bind (only after the TLS proxy and firewall are configured):

```bash
export JARVIS_CONTROL_TOKEN="a-long-random-secret-from-your-secret-manager"
python -m orchestration.remote_api --host 127.0.0.1 --port 8765 \
  --db /durable/jarvis/local_tasks.sqlite3
```

The proxy should forward to loopback; there is no reason to bind the app to
`0.0.0.0` when a local reverse proxy is available.

## What this does not solve

- SQLite remains single-host storage. This API does not create distributed
  coordination or multi-host locking.
- The worker and Ollama still need to run on an available computer.
- There is no always-on cloud inference, cloud database, remote MCP transport,
  or automatic connection to ChatGPT in this change.
- A free-tier provider may sleep, impose quotas, or delete inactive resources.
  This code has not been deployed or tested against a cloud provider.

Use this API as a secured control-plane boundary for one host, not as proof
that Jarvis is now a continuously operating cloud service.
