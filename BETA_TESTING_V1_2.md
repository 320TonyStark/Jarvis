# Jarvis V1.2 beta — Chromebook browser acceptance test

This beta has a browser-native install path. It is designed to avoid ChromeOS Linux package installation, Terminal commands, extracting installer archives, and moving files into Linux files.

## Install Jarvis on the Chromebook

1. Open the Jarvis V1.2 browser beta page: https://320tonystark.github.io/Jarvis/
2. Wait for the first-run model download to finish. It needs an internet connection and may take several minutes.
3. In Chrome, use the install icon in the address bar or Chrome menu → **Install Jarvis** / **Save and share → Install page as app** (the wording depends on Chrome version).
4. Confirm installation. Jarvis should appear in the Chromebook launcher and open in its own app window.

If the page is not available yet, the GitHub Pages deployment has not completed or Pages has not been enabled for this repository. Do not fall back to Terminal or manual file copying; report that the page is unavailable.

## What this browser beta does

- Runs a small language model inside Chrome using WebGPU.
- Performs inference on the Chromebook; prompts are not sent to a hosted AI inference API.
- Uses browser-managed caching for the model and app shell.
- Can be installed as a Chrome app/PWA and launched from the app launcher.
- Does not require Ollama, Python, a local server, a Debian package, or the Jarvis Linux backend.

The first model download is served by the configured model/library distribution endpoints and requires internet. After it has been cached, the app shell is available offline; do not assume the model will be available offline until its first load has completed successfully.

## Important V1.2 boundary

This is a browser-native assistant beta, not the full Jarvis production backend. The persistent SQLite task queue, MCP server, background worker, and ten-studio production controls are not included in this browser-only build. Those features still require the separate local backend and are not claimed to work in this PWA. Unreal Engine builds remain a separate task for the Unreal-capable Jarvis host.

## Human acceptance checklist

Report each item as PASS, FAIL, or NOT TESTED:
- [ ] Beta page opens in Chrome without downloading an installer archive.
- [ ] Chrome offers an install option and Jarvis installs as an app.
- [ ] Jarvis appears in the Chromebook launcher.
- [ ] Jarvis opens in its own app window.
- [ ] First-run WebGPU model download completes.
- [ ] A simple prompt receives a response.
- [ ] A second prompt receives a response without re-downloading the model.
- [ ] Closing and reopening Jarvis works.
- [ ] The app shell opens offline after it has been installed (model inference offline is a separate check).
- [ ] The interface clearly reports WebGPU/model startup failures instead of appearing frozen.

## Feedback

Device / Chromebook model:
ChromeOS version:
Chrome version:
Jarvis beta URL opened: yes/no
Install option shown: yes/no
Install: PASS / FAIL
Launcher entry: PASS / FAIL
Model download: PASS / FAIL
Local inference: PASS / FAIL
Restart: PASS / FAIL
Offline app shell: PASS / FAIL
What worked:
What failed:
Exact error text (remove personal data):
Approximate model download time:
How responsive did Jarvis feel?

Do not paste passwords, tokens, private project files, or personal data into test reports.

## Known limits

- This is a browser-only beta; it does not prove the full desktop backend or task worker.
- WebGPU availability and performance depend on ChromeOS, Chrome, graphics drivers, and available memory.
- The model is downloaded on first run; the first launch needs internet.
- The GitHub Pages URL must be enabled and its deployment must pass before installation is possible.
- The PWA is a testing route, not a claim that the Debian/AppImage desktop installers have become self-installing.
- No Unreal build, packaged-game playtest, or 60 FPS result is claimed.
