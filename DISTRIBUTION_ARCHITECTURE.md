# Jarvis distribution and execution architecture

## Decision: GitHub-native delivery, local-first execution

Jarvis uses GitHub for source control, automated builds and tests, and release downloads. The Jarvis Desktop application, task queue, and AI worker run locally.

This keeps the normal operating path free of paid hosting and does not treat GitHub Actions as an always-on application server or hosted model worker.

## What runs where

| Responsibility | Selected system | What it provides |
| --- | --- | --- |
| Source of truth and code review | GitHub repository | Versioned source, branches, pull requests, review history |
| Build and regression checks | GitHub Actions | Repeatable CI and installer builds on temporary runners |
| Distribution | GitHub Releases | Versioned Debian and x86_64 AppImage downloads |
| Jarvis UI and control API | Local Jarvis Desktop | Local browser UI and loopback-only API |
| Queue and task history | Local SQLite | Durable state on the computer running Jarvis |
| Model inference and worker | Local Ollama + Jarvis worker | Local model inference and task execution |

## Operating model

1. Use GitHub branches and pull requests for code changes.
2. Run GitHub Actions to validate code and build both Linux installers.
3. Publish release assets only from an explicit version tag or an explicit manual workflow dispatch naming the release tag.
4. Install and run Jarvis Desktop locally with Python 3.10+ and Ollama available.
5. Keep SQLite and workspace data on that computer and back them up together.

## Important limitations

- GitHub access is repository access; it does not grant access to the user's local filesystem, browser session, Ollama process, or private task database.
- AppImage and Debian packages use the host's Python runtime and local Ollama; model weights are not bundled.
- GitHub Actions runners are temporary. They are for builds and tests, not persistent worker processes, model inference, or durable application data.
- A remote always-on Jarvis service would require a separately designed worker, persistent database, authentication, and an approved hosting budget. It is not part of the current local-first design.
- The authenticated HTTP API is a single-host control interface and must remain loopback-only unless a separately reviewed network-security design is implemented.

## Security and cost boundaries

- Do not commit credentials, tokens, or model secrets.
- Do not expose the local stdio MCP process as a network service.
- Do not expose the built-in HTTP server directly to the public internet.
- Do not enable paid cloud services or billing as part of this architecture.
- Do not claim a deployment, live worker, real-model acceptance, game build, playtest, or performance result without corresponding evidence.

**Status:** GitHub-native CI and release delivery with local-first execution.
