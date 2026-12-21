# Jarvis hosting and distribution decision

## Decision: GitHub-native delivery, local-first execution

Jarvis will not depend on Cloudflare. The selected alternative is GitHub for
source control, automated builds/tests, and release downloads, paired with the
local Jarvis Desktop application for actual execution.

This choice keeps the normal operating path at $0 and uses the GitHub
integration already available for repository work. It does **not** pretend
GitHub is an always-on application server or a hosted Ollama worker.

## What runs where

| Responsibility | Selected system | What it provides |
| --- | --- | --- |
| Source of truth and code review | GitHub repository | Versioned source, branches, pull requests, review history |
| Build and regression checks | GitHub Actions | Repeatable CI and installer builds on temporary runners |
| Distribution | GitHub Releases | Versioned Debian and x86_64 AppImage downloads |
| Jarvis UI and control API | Local Jarvis Desktop | Local browser UI and loopback-only API |
| Queue and task history | Local SQLite | Durable state on the computer running Jarvis |
| Model inference and worker | Local Ollama + Jarvis worker | No hosted model fees; uses local compute |

## Why this replaces Cloudflare

- No Cloudflare account, dashboard, API token, Worker, Pages project, or D1
  database is needed for the selected architecture.
- GitHub Actions and GitHub Releases are accessible through the connected
  GitHub integration for repository changes, CI inspection, and release
  asset management.
- The actual Jarvis application runs locally, so it does not need a public
  web host to provide its UI or task queue.
- GitHub Actions runners are temporary. They are for builds and tests, not
  persistent worker processes, Ollama inference, or durable application data.

## Important limitations

- GitHub access is repository access; it does not grant access to the user's
  Chromebook filesystem, browser session, local Ollama process, or private
  local task database.
- AppImage and Debian packages use the host's Python runtime and local Ollama;
  the model weights are not bundled. First-time setup still requires the
  documented local prerequisites.
- A remote always-on Jarvis service would need a separately designed worker,
  persistent database, authentication, and a hosting budget. That is not
  part of this $0 design.
- The existing authenticated HTTP API is a single-host control interface.
  It must remain loopback-only unless a separately reviewed TLS, firewall,
  authentication, and persistence design is implemented.

## Operating model

1. Use GitHub branches and pull requests for every code change.
2. Run GitHub Actions to validate code and build both Linux installers.
3. Publish release assets only from an explicit version tag or an explicit
   manual workflow dispatch naming the release tag.
4. Install and run Jarvis Desktop on the local computer with Python 3.10+
   and Ollama available.
5. Keep SQLite and workspace data on that computer and back them up together.

## Security and cost boundaries

- Do not commit credentials, tokens, or model secrets.
- Do not expose the local stdio MCP process as a network service.
- Do not expose the built-in HTTP server directly to the public internet.
- Do not enable paid cloud services or billing as part of this architecture.
- Do not claim a deployment, live worker, real-model acceptance, game build,
  playtest, or performance result without corresponding evidence.

**Status:** GitHub-native CI and release delivery with local-first execution
is the selected no-Cloudflare architecture. No Cloudflare deployment or paid
cloud hosting is required.
