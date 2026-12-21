# Install Jarvis Desktop on ChromeOS

Jarvis Desktop is a local application window backed by the Jarvis process running in your Linux development environment. It does not require hosting or a subscription.

1. Update your local repository to the desktop-app branch after it is merged.
2. From the repository folder in the Linux terminal, start it with `python3 -m desktop.server`.
3. Wait for the launcher to print the local URL and control token.
4. Open the URL in Chrome. In Settings, paste the token and save the connection.
5. Install the page as an app using Chrome's install icon or menu.

The launcher starts the AI worker automatically. Ollama must already be installed, running, and have the selected model downloaded. Closing the launcher stops the worker and local API. The app's cached shell may still open, but it cannot process tasks while the local service is stopped.
