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
- Workers AI currently documents a free allocation of 10,000 Neurons per day.
  Requests beyond that free allocation require a paid plan or stop working,
  depending on the account plan and configuration.
- Workers Free has request and CPU limits; D1 has separate daily read/write
  limits. Review Cloudflare's current pricing before increasing usage.

## Deploy from the Cloudflare dashboard

Ask a parent or guardian to help create/manage the hosting account and set the
private password. Do not share the password or account tokens in ChatGPT,
GitHub files, screenshots, or public messages.

1. Sign in to Cloudflare and open Workers & Pages.
2. Create a D1 database named jarvis-cloud.
3. Open the new database's details and copy its database ID.
4. In GitHub, open this repository and switch to the
   cloudflare-cloud-first branch.
5. Open cloudflare/wrangler.jsonc and click the pencil (Edit) button.
6. Replace REPLACE_WITH_YOUR_D1_DATABASE_ID with the database ID copied in
   step 3. Keep the quotation marks around the ID. Commit the edit to the
   cloudflare-cloud-first branch.
7. In the D1 database's Console, paste the complete contents of
   cloudflare/schema.sql and run it once.
8. Go to Workers & Pages and create a Worker connected to the Jarvis GitHub
   repository. Select the cloudflare-cloud-first branch.
9. Set the root directory to cloudflare if Cloudflare asks for it. The Worker
   config file is wrangler.jsonc and the entry point is src/index.js.
10. The configuration declares three bindings: DB (the jarvis-cloud D1
    database), AI (Workers AI), and ASSETS (the public folder). Check that
    Cloudflare shows all three bindings for the Worker.
11. In the Worker's Settings, open Variables and Secrets. Add a secret named
    ADMIN_PASSWORD. Use a unique password with at least 16 characters. Never
    put it in GitHub.
12. Deploy the Worker. Cloudflare will show a workers.dev address.
13. Open that address. When the browser asks for credentials, enter username
    jarvis and the password you set as ADMIN_PASSWORD.

If the Git integration asks for a build command, leave it blank. The project
does not require a build step.

## Optional terminal deployment

This is only an alternative way to deploy. The deployed service does not depend
on your computer remaining on.

From the repository root:

    cd cloudflare
    npm install
    npx wrangler d1 create jarvis-cloud

Copy the database ID printed by Wrangler into wrangler.jsonc. Then run:

    npx wrangler d1 execute jarvis-cloud --remote --file=./schema.sql
    npx wrangler secret put ADMIN_PASSWORD
    npx wrangler deploy

Wrangler will ask you to sign in to Cloudflare in a browser. The password is
entered into the terminal prompt and is not committed to the repository.

## Official references

- Workers Free pricing:
  https://www.cloudflare.com/plans/developer-platform-pricing/
- Workers AI pricing:
  https://developers.cloudflare.com/workers-ai/platform/pricing/
- D1 setup:
  https://developers.cloudflare.com/d1/get-started/
- Workers AI binding:
  https://developers.cloudflare.com/workers-ai/get-started/workers-wrangler/
