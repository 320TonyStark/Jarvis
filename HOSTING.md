# Hosting Jarvis without Cloudflare

Jarvis is now a standard Node.js application. It does not require Cloudflare Workers, D1, Wrangler, or Workers AI.

## Recommended first host: Railway

Railway is the initial deployment target because it can host the Node.js service and a PostgreSQL database in one project. The application itself remains portable to other Node.js + PostgreSQL hosts.

1. Connect the Railway app in ChatGPT when prompted, or open https://railway.com/ and sign in with a parent/guardian's help.
2. Create a new Railway project from the GitHub repository `320TonyStark/Jarvis`.
3. Select branch `portable-cloud-clean`.
4. Add a PostgreSQL service to the same Railway project.
5. In the Jarvis service variables, set:
   - `DATABASE_URL` to the PostgreSQL service's private connection URL (use Railway's variable reference rather than copying credentials into source).
   - `ADMIN_PASSWORD` to a unique random password of at least 16 characters.
   - `AI_PROVIDER` to `openai-compatible` or `ollama`.
   - `AI_BASE_URL` and `AI_MODEL` for the chosen provider.
   - `AI_API_KEY` only when the selected provider requires it.
6. Set the service start command to `npm start`. Railway's included `railway.json` already declares this and `/api/health` as the health check.
7. Generate a public domain for the Jarvis web service. Keep the PostgreSQL service private.
8. Open the public domain and authenticate with username `jarvis` and the `ADMIN_PASSWORD` you configured.

The server creates the PostgreSQL tables and indexes at startup. No manual SQL console step is required.

## Environment variables

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | PostgreSQL connection URL |
| `ADMIN_PASSWORD` | Yes | Private dashboard password; minimum 16 characters |
| `PORT` | Host-provided | HTTP listen port |
| `AI_PROVIDER` | For AI runs | `openai-compatible` (default) or `ollama` |
| `AI_BASE_URL` | For AI runs | Provider base URL |
| `AI_MODEL` | For AI runs | Exact model identifier supported by provider |
| `AI_API_KEY` | Sometimes | Provider API key; store only as a host secret |
| `AI_TIMEOUT_MS` | No | Model request timeout, capped at 180 seconds |
| `DB_POOL_SIZE` | No | PostgreSQL connection pool size, default 5 |
| `MAX_ACTIVE_MODEL_RUNS` | No | Per-instance model concurrency cap, default 1 and maximum 8 |
| `PGSSLMODE` | No | Set `disable` only for trusted private networking, or `require` for verified TLS |

## AI inference choices

### OpenAI-compatible provider

Set `AI_PROVIDER=openai-compatible`, `AI_BASE_URL=https://api.openai.com/v1`, `AI_MODEL` to a model available to the account, and `AI_API_KEY` as a private secret. The model provider bills independently; a ChatGPT subscription does not include API credits.

Other providers with a compatible `/chat/completions` endpoint can be used by changing the base URL, model, and key.

### Ollama

Set `AI_PROVIDER=ollama`, `AI_BASE_URL` to an Ollama server reachable from the Jarvis service, and `AI_MODEL` to a model installed on that server. Ollama must run on a machine/service with enough memory and compute. It is not automatically supplied by Railway and may not be economical to host continuously.

## Security and operating boundaries

- Never put passwords, database URLs, or API keys in GitHub files, issues, screenshots, or chat.
- Use host-managed secret variables and private database networking.
- The public app uses HTTP Basic authentication; use the hosting platform's HTTPS domain.
- Keep the database private and restrict its credentials to this service.
- Generated files are validated and stored as text. They are not executed by the server.
- The AI task endpoint starts with one active model run per service instance. Additional requests are returned to the queue with HTTP 429. Keep one app replica until distributed concurrency and leases are implemented.
- On startup, any task left in `running` is returned to `queued`. This recovers requests interrupted by a process restart. Keep one app replica: this process-local recovery is not safe for multiple replicas until database-backed worker leases are added.
- Do not expose unrestricted shell, deployment, database-admin, or secret access to generated agents.

## Verification checklist

Do not call the system live until each item is evidenced:

- [ ] Railway service built from the selected GitHub branch.
- [ ] PostgreSQL connection succeeds.
- [ ] `GET /api/health` returns `ok: true`.
- [ ] Dashboard requires authentication.
- [ ] A test task can be created and listed.
- [ ] A test AI task returns a validated file package.
- [ ] Files can be listed, viewed, and downloaded.
- [ ] Restarting the service preserves tasks and artifacts.
- [ ] CI unit and PostgreSQL integration tests pass.

A successful deploy is not proof that generated games run or pass playtests.
