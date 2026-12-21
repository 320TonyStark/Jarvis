# Jarvis Desktop

Jarvis Desktop is a local-first application interface served by the Jarvis control API. It uses the existing SQLite queue and bearer-token API; no cloud service or paid API is required.

## Start from source

From the repository root, run:

```bash
python3 -m desktop.server
```

The launcher starts the local worker and desktop web server, creates a random control token, and prints the local URL and token. Open the URL in Chrome and paste the token into **Settings**. Keep the launcher process running while using Jarvis. The service binds to loopback only.

If the worker is already running separately, use `--no-worker`. To choose another model, use `--model MODEL_NAME`. The default is `qwen2.5-coder:1.5b`.

## Release downloads

The [GitHub Releases page](https://github.com/320TonyStark/Jarvis/releases) provides a portable x86_64 AppImage and a Debian package. Follow [INSTALL.md](INSTALL.md) for download, first-run requirements, ChromeOS limitations, and stop instructions. See [RELEASES.md](RELEASES.md) for packaging details.

## Security and current limits

- The server binds to `127.0.0.1` only; it is not exposed to your network.
- The API token is generated on each launch and stored in session storage by the browser.
- The PWA never sends tasks to a hosted model provider.
- V1 exposes task submission, task listing, queue health and task status. It does not yet expose arbitrary filesystem access, code execution, agent controls, or artifact browsing.
- The worker is a separate local process started and supervised by the launcher. Worker health is not yet independently heartbeat-reported in the UI.
- The AppImage is a single downloadable file, but it uses the host's Python 3.10+ runtime and local Ollama installation. It is not a fully self-contained runtime.
