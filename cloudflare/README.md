# Jarvis Cloud Workshop

This is the first cloud-hosted runtime for Jarvis. Cloudflare Workers hosts the
web app and API, D1 stores tasks and results, and Workers AI performs on-demand
inference. After deployment, the app runs on Cloudflare; your Mac does not need
to stay on.

## What this version does

- Password-protected private dashboard.
- Creates tasks assigned to one of ten independent studios.
- Saves tasks and AI results in a Cloudflare D1 database.
- Runs one cloud AI task when you click Run with cloud AI.
- Shows queued, running, completed, and failed task counts.
- Uses Workers AI without an OpenAI API key.

## Honest limits

- This is an on-demand single-task AI worker, not 500 active agents.
- The ten studios are assignment categories; the 500 registered role identities
  are not yet individually scheduled or independently running.
- AI output is saved as a proposal. This version does not edit repository files,
  run game engines, execute generated code, or claim that tests passed.
- Workers AI, Workers, and D1 have plan-specific usage limits. Check Cloudflare's
  current pricing and usage dashboard before increasing usage.

## Cloudflare Git deployment

The deployment config is at the repository root as `wrangler.jsonc`. This is
deliberate: Cloudflare Workers Builds looks for Wrangler configuration in the
selected root directory. Keeping the config at the repository root removes the
nested-directory lookup that caused the previous build failure.

Use these settings:

- Production branch: `cloudflare-cloud-first`
- Build command: blank / None
- Deploy command: `npx --yes wrangler@4 deploy`
- Root directory: blank (Cloudflare's default repository root, shown as `/`)
- Build variables: none
- Build token: use the account's automatically generated Cloudflare build token,
  or a valid token authorized to deploy Workers. The display name is not a secret.

The root config deploys Worker `jarvis`, with code at
`cloudflare/src/index.js` and static files at the repository-root `public/`
directory. The root-level public directory is intentional: it gives the
Cloudflare build environment a simple, unambiguous assets path. The nested
`cloudflare/public/` copy is retained for manual deployments launched from
inside `cloudflare/`.

## One-time runtime setup

Ask a parent or guardian to help manage the hosting account and private password.
Do not share the password or account tokens in ChatGPT, GitHub files, screenshots,
or public messages.

1. The D1 database `jarvis-cloud` already exists. Its ID is recorded in both
   Wrangler configs.
2. In the D1 database Console, run the complete contents of
   `cloudflare/schema.sql` once.
3. Confirm the Worker has the D1 binding named `DB` pointing to
   `jarvis-cloud`, the Workers AI binding named `AI`, and the assets binding
   named `ASSETS`. These are declared in the Wrangler configs.
4. In the Worker's Settings, open Variables and Secrets. Add a secret named
   `ADMIN_PASSWORD` with a unique value of at least 16 characters. Never put
   this password in GitHub or ordinary build variables.
5. Deploy from the Git-connected build.
6. Open the Worker's `workers.dev` address. Use username `jarvis` and the
   password configured as `ADMIN_PASSWORD`.

## Manual deployment fallback

If Cloudflare's Git build integration continues failing, the same root config
can be deployed from any trusted machine with Node.js and Wrangler:

    npx --yes wrangler@4 deploy

Wrangler will request Cloudflare authentication. This fallback does not mean
the deployed Worker runs on that machine; Cloudflare hosts it after deployment.

## Official references

- Workers Builds troubleshooting:
  https://developers.cloudflare.com/workers/ci-cd/builds/troubleshoot/
- Workers Builds configuration:
  https://developers.cloudflare.com/workers/ci-cd/builds/configuration/
- Workers pricing: https://www.cloudflare.com/plans/developer-platform-pricing/
- Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- D1 setup: https://developers.cloudflare.com/d1/get-started/
