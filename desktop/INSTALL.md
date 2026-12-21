# Install Jarvis Desktop from GitHub Releases

Jarvis Desktop is distributed as a Debian installer for x86_64 Linux environments, including the Chromebook Linux development environment on x86_64 devices.

## Graphical installation (no terminal command needed)

1. Open the [Jarvis GitHub Releases](https://github.com/320TonyStark/Jarvis/releases) page.
2. Under the latest release, download **jarvis-desktop_VERSION_amd64.deb**. Do not download the source-code ZIP or TAR.GZ files.
3. Open your system's file manager and locate the downloaded `.deb` file.
4. On ChromeOS, move or copy the file into **Linux files** if it is in the shared Downloads folder. Right-click it and choose **Install with Linux** (wording may vary by ChromeOS version), then approve the installation prompt.
5. On other Debian-based Linux desktops, double-click the `.deb` file and approve the package install in the graphical software installer. If that desktop has no graphical package installer, use the terminal fallback below.
6. After installation, find **Jarvis Desktop** in your applications launcher and open it.

The operating system must ask you to approve installation. A browser download cannot silently install an application, and the package does not bypass the operating system's security prompt.

### Terminal fallback

From the folder containing the downloaded package, run:

```bash
sudo apt install ./jarvis-desktop_VERSION_amd64.deb
```

## First launch requirements

Ollama is a separate local prerequisite; it is not bundled in the installer. If Ollama is not installed, install it using its official instructions. Then download Jarvis's default model:

```bash
ollama pull qwen2.5-coder:1.5b
```

Jarvis Desktop starts its local service and worker, then opens Jarvis in your browser. The service binds only to `127.0.0.1`; do not expose it to a network.

## Stop Jarvis

Launch **Stop Jarvis Desktop** from the applications launcher. The task database and generated workspace are stored under `~/.local/share/jarvis/`; logs and the process ID are stored under `~/.local/state/jarvis/`.

## Requirements and scope

- x86_64 / amd64 Linux environment. This first package is not for ARM Chromebooks or Windows/macOS.
- Python 3.10+ and `xdg-utils` are installed by the Debian package dependencies.
- Ollama and the model are separate prerequisites. No paid API or cloud service is used.
- The package installs the desktop launcher and application files; it does not bundle the Ollama model.
- Your queue and generated files remain in your home directory across application upgrades and uninstall/reinstall operations.
