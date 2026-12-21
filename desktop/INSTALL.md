# Install Jarvis Desktop from GitHub Releases

Jarvis Desktop is distributed as a Debian package for x86_64 Linux environments, including the Chromebook Linux development environment on x86_64 devices.

## Download and install

1. Open the [Jarvis GitHub Releases](https://github.com/320TonyStark/Jarvis/releases) page.
2. Download the asset named jarvis-desktop_VERSION_amd64.deb from the release.
3. Open the downloaded file from the Linux Files area, or install it from the Linux terminal:

   sudo apt install ./jarvis-desktop_VERSION_amd64.deb

4. Install Ollama in the Linux environment if it is not already installed, then download the default model:

   ollama pull qwen2.5-coder:1.5b

5. Launch Jarvis Desktop from the ChromeOS app launcher. It starts the local service and worker, then opens Jarvis in your browser. You can install the web interface as a Chrome app from Chrome's install control if you want its own browser window.

## Stop Jarvis

Launch Stop Jarvis Desktop from the app launcher. The task database and generated workspace are stored under ~/.local/share/jarvis/; logs and the process ID are stored under ~/.local/state/jarvis/.

## Requirements and scope

- x86_64 / amd64 Linux environment. This first package is not for ARM Chromebooks.
- Python 3.10+ and xdg-utils are installed by the Debian package dependencies.
- Ollama is a separate prerequisite; it is not bundled, and the model must be downloaded separately. No paid API or cloud service is used.
- The app binds only to 127.0.0.1. Keep the service local; do not expose it to a network.
- The package installs the desktop launcher and application files. It does not bundle a copy of the Ollama model.
- Your queue and generated files remain in your home directory across application upgrades and uninstall/reinstall operations.
