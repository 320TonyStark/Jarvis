# Download and install Jarvis

Jarvis has two delivery paths. The Chromebook beta uses a browser-installed app so it does not depend on ChromeOS Linux package installation. The traditional Linux desktop package remains available for Linux distributions that support Debian packages.

## Chromebook: install the browser beta without Terminal

1. Open https://320tonystark.github.io/Jarvis/ in Chrome.
2. Wait for the initial on-device model download to complete.
3. Choose the install icon in Chrome's address bar, or open Chrome menu → **Install Jarvis** / **Save and share → Install page as app**.
4. Confirm. Jarvis opens in its own window and appears in the Chromebook launcher.

This browser route does not require the Linux development environment, Python, Ollama, a Debian package, Terminal, or manual file copying. It uses WebGPU for local inference. Internet is required for the first model download; the app shell is cached by the browser.

The browser beta currently provides the local assistant experience only. It does not include the persistent SQLite queue, MCP server, background worker, or ten-studio production backend.

## Traditional Linux desktop package

For supported Debian-based Linux desktops, download the Debian package from the Jarvis GitHub Releases page and install it using that distribution's package manager.

**ChromeOS caveat:** recent ChromeOS versions have deprecated the Files-app graphical Debian installation flow. The traditional Linux package may therefore require Terminal installation on ChromeOS and is not the supported no-Terminal beta path.

## Requirements and scope

- Browser beta: current Chrome with WebGPU support; internet for the initial model download; enough available memory for the selected model.
- Linux desktop package: x86_64 / amd64 Debian-based Linux, Python 3.10+, and local Ollama.
- No paid AI API is used for browser inference.
- The browser beta and Linux desktop backend are distinct builds with different capabilities.
