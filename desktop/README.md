# Jarvis Web

Jarvis is a browser-based, local-first AI assistant and task workshop. Open its local address in Chrome; no Android APK or hosted AI service is required. The browser provides the chat and task interface while the Python control service, SQLite queue, and Ollama model run locally on the Chromebook's Linux environment.

## Start Jarvis

From the repository root, run:

```bash
python3 -m desktop.server
```

The launcher starts the local worker and web server, creates a random control token, and prints the local URL. Open that URL in Chrome and keep the launcher process running while using Jarvis. The service binds to loopback only.

If the worker is already running separately, use `--no-worker`. To choose another model, use `--model MODEL_NAME`. The default is `qwen2.5-coder:1.5b`. The browser's **Chat with Jarvis** view sends a bounded conversation to the authenticated local server, which calls Ollama's `/api/chat` endpoint. Chat messages are processed locally and are not sent to a hosted AI provider.

## Optional Chrome installation

When Chrome offers the **Install Jarvis** control, use it to add Jarvis to the Chromebook Launcher and open it in its own app window. If Chrome does not offer installation, use the local URL as a normal browser tab. PWA installation depends on the browser's installability checks and is optional; the browser version remains the primary supported interface.

The local service and Ollama must remain running for AI chat and live task data. The service worker caches the interface shell only; it does not cache API responses or run the AI worker in the background.

## Security and current limits

- The server binds to `127.0.0.1` only; it is not exposed to your network.
- The chat endpoint requires the generated bearer token, accepts only user/assistant messages, and limits message count and size.
- The browser app never sends prompts to a hosted model provider.
- Chat history currently lives in the open browser session and is not a durable cross-device memory.
- Chat can answer and plan work, but does not itself have direct shell, filesystem, repository, or browser-control access.
- V1 task features expose task submission, task listing, queue health and task status. They do not yet expose arbitrary filesystem access, code execution, agent controls, or artifact browsing.
- The worker is a separate local process started and supervised by the launcher. Worker health is not yet independently heartbeat-reported in the UI.
