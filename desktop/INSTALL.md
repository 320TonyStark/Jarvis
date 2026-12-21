# Install Jarvis Desktop from GitHub Releases

Jarvis Desktop is distributed as a Debian package for x86_64 Linux environments. It can be used in the Linux development environment on compatible x86_64 Chromebooks.

## Chromebook installation

**Important:** Recent ChromeOS versions have deprecated installing and uninstalling Linux `.deb` apps through the Files app. The old **Install with Linux** menu item and double-click installer may be unavailable. This is a ChromeOS change, not a fault with the Jarvis package. See [Google's ChromeOS Linux feature deprecations](https://developers.google.com/chromeos/app-development/develop/news#feature-deprecations).

1. Open the [Jarvis GitHub Releases](https://github.com/320TonyStark/Jarvis/releases).
2. Download **jarvis-desktop_VERSION_amd64.deb** from the release assets. Do not download the source-code ZIP or TAR.GZ files.
3. In the ChromeOS Files app, move the downloaded `.deb` file into **Linux files**.
4. Open the **Terminal** app.
5. Run the following command, replacing `VERSION` with the version in the downloaded filename. For the V1.0.0 release, copy and paste this exact command:

```bash
sudo apt install ./jarvis-desktop_1.0.0_amd64.deb
```

6. Read the package changes shown by APT and confirm when prompted. After installation, open **Jarvis Desktop** from the ChromeOS app launcher under **Linux apps**.

ChromeOS currently requires package installation through the Linux package manager; downloading a file cannot silently install an app. The package remains a normal Debian package and can also be installed on compatible Debian-based Linux desktops.

## First launch requirements

Ollama is a separate local prerequisite; it is not bundled in the installer. Install Ollama using its official instructions, then download Jarvis's default model:

```bash
ollama pull qwen2.5-coder:1.5b
```

Jarvis Desktop starts its local service and worker, then opens Jarvis in your browser. The service binds only to `127.0.0.1`; do not expose it to a network.

## Stop Jarvis

Launch **Stop Jarvis Desktop** from the applications launcher. The task database and generated workspace are stored under `~/.local/share/jarvis/`; logs and the process ID are stored under `~/.local/state/jarvis/`.

## Requirements and scope

- x86_64 / amd64 Linux environment. This package is not for ARM Chromebooks or Windows/macOS.
- Python 3.10+ and `xdg-utils` are installed by the Debian package dependencies.
- Ollama and the model are separate prerequisites. No paid API or cloud service is used.
- The package installs the desktop launcher and application files; it does not bundle the Ollama model.
- Your queue and generated files remain in your home directory across application upgrades and uninstall/reinstall operations.
