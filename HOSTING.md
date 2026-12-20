# Hosting Jarvis under the $0-only rule

**Do not deploy or provision paid or metered infrastructure.** Jarvis has a binding requirement to cost exactly $0. Read [FREE_ONLY.md](FREE_ONLY.md) before changing hosting, AI, or infrastructure settings.

## Current status

- The Railway project was created for inspection but intentionally has **zero services, zero databases, zero volumes, zero buckets, and no deployment**.
- Do not add a Railway service, PostgreSQL database, volume, bucket, domain, or deployment. Do not attach a payment method or enable billing.
- Railway is not approved as a free hosting solution for this project.
- The Node.js runtime rejects every hosted inference provider and every non-loopback model URL. Its only supported route is local Ollama on the same machine.
- Do not configure API keys or remote model endpoints. Paid inference is disabled in code.
- The application is portable Node.js + PostgreSQL software, but portability does not make a hosting provider free.

## What is allowed now

### Local development (free software, existing hardware)

Use Node.js, PostgreSQL, Python, and other open-source dependencies on hardware already available to the project. This is local development, not cloud hosting.

```bash
npm install
npm test
npm start
```

Set `DATABASE_URL` to a local PostgreSQL database and set a private `ADMIN_PASSWORD` of at least 16 characters. Never commit credentials or paste them into chat.

### Local AI with Ollama

Ollama can run models on hardware already owned by the project. It has no per-request API charge, but it uses local compute and may be too demanding for the available hardware. Do not rent a GPU or machine to run it.

Configure `AI_PROVIDER=ollama`, `AI_BASE_URL=http://127.0.0.1:11434`, and a model already installed locally. The runtime validates that the URL is loopback-only; remote Ollama hosts are rejected. Local inference must not be described as cloud inference.

### GitHub Actions

Continue using public-repository CI only within verified free allowances. Avoid paid add-ons, paid runners, increased quotas, or any workflow setting that can create charges. If free allowance or billing behavior is uncertain, disable the workload until verified.

## Gate for any future cloud host

A cloud service may be considered only after all of the following are verified for the exact plan and expected workload:

1. The app service, database, storage, bandwidth, and required supporting services are all $0.
2. The plan does not require a payment method that exposes the account to automatic charges.
3. There are no paid trials, expiring credits, automatic upgrades, billable overages, or usage-based charges.
4. The service can meet the actual runtime requirements without silently sleeping, deleting required data, or demanding an upgrade.
5. The current provider terms and quotas are documented in the repository.

If even one item cannot be verified, **do not deploy**. Keep the cloud deployment blocked and continue with free local development and public-repository CI.

## AI inference gate

- Paid APIs, including paid OpenAI-compatible endpoints, are prohibited.
- A ChatGPT subscription does not include API credits.
- Hosted inference is disabled in code. The runtime accepts only local Ollama on loopback.
- Do not launch an autonomous swarm against an unverified or metered model endpoint.
- Never place API keys, passwords, database URLs, or billing details in source files, GitHub issues, screenshots, or chat.

## Security and operating boundaries

- Keep secrets out of source control and chat.
- Do not expose unrestricted shell, deployment, database-admin, or secret access to generated agents.
- Generated files are validated and stored as text. They are not automatically executed by the server.
- Keep one app replica until database-backed worker leases and multi-instance recovery are implemented and tested.

## Verification checklist

Before calling any future deployment live, provide evidence that:

- [ ] The complete hosting stack is guaranteed to cost $0, with no billing or overage path.
- [ ] The app builds and starts from the selected branch.
- [ ] Database connectivity and persistence work.
- [ ] `GET /api/health` returns `ok: true`.
- [ ] Dashboard authentication works.
- [ ] A test task can be created and listed.
- [ ] Only an approved $0 AI inference path is used.
- [ ] A test AI task returns a validated file package.
- [ ] Files can be listed, viewed, and downloaded.
- [ ] Restarting the service preserves tasks and artifacts.
- [ ] CI unit and PostgreSQL integration tests pass.

A successful deploy is not proof that generated games run or pass playtests. A free signup or free trial is not proof of $0 operation.
