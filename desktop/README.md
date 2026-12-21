# Jarvis Desktop

Jarvis Desktop is a local-first installable PWA served by the Jarvis control API. It uses the existing SQLite queue and bearer-token API; no cloud service or paid API is required.

## Start

From the repository root, run:

```bash
python3 -m desktop.server
```

The launcher starts the local worker and the desktop web server, creates a random control token, and prints the local URL and token. Open the URL in Chrome and paste the token into **Settings**. Keep the launcher process running while using Jarvis. The service binds to loopback only.

If the worker is already running separately, use `--no-worker`. To choose another model, use `--model MODEL_NAME`. The default is `qwen2.5-coder:1.5b`.

## Install on ChromeOS

1. Open the local URL printed by the launcher in Chrome.
2. Open Chrome's install control in the address bar, or use the browser menu's **Install page as app** option when available.
3. Confirm **Install**. Jarvis then appears in the launcher and opens in its own window.

The first load and installation require the local server. The app shell is cached for later launches, but live queue operations require the local service and worker to be running.

## Security and current limits

- The server binds to `127.0.0.1` only; it is not exposed to your network.
- The API token is generated on each launch and stored in session storage by the browser.
- The PWA never sends tasks to a hosted model provider.
- V1 exposes task submission, task listing, queue health and task status. It does not yet expose arbitrary filesystem access, code execution, agent controls, or artifact browsing.
- The worker is a separate local process started and supervised by the launcher. Worker health is not yet independently heartbeat-reported in the UI.

## GitHub Release installer

For x86_64 Chromebook Linux, download the Debian installer from the [GitHub Releases page](https://github.com/320TonyStark/Jarvis/releases). Follow [INSTALL.md](INSTALL.md) for installation and first-run setup. See [RELEASES.md](RELEASES.md) for build and publishing details.
