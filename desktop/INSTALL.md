# Download and install Jarvis Desktop

Jarvis Desktop provides a Debian package for installation into the ChromeOS Linux environment and a portable AppImage for compatible Linux desktops.

## Chromebook / ChromeOS: install once, then launch from the app launcher

ChromeOS exposes Linux applications through its app launcher when their Debian package installs a valid desktop entry in the Linux environment. Jarvis includes that desktop entry, so after the package is installed, look for **Jarvis** in the Chromebook launcher under the Linux apps group.

1. Enable the Chromebook's Linux development environment if it is not already enabled.
2. Download **jarvis-desktop_VERSION_amd64.deb** from the [Jarvis GitHub Releases](https://github.com/320TonyStark/Jarvis/releases) page. Do not download the source-code ZIP or TAR.GZ files.
3. Open the ChromeOS **Terminal** app and install the downloaded package from the Downloads folder after making it available to Linux files:

   ```bash
   sudo apt install ./jarvis-desktop_1.0.0_amd64.deb
   ```

4. Open the Chromebook app launcher and search for **Jarvis** in the Linux apps group.
5. Click Jarvis. It starts the local worker and service, then opens the Jarvis interface in your browser.

The terminal is needed for the initial package installation because current ChromeOS versions do not consistently provide a graphical .deb installer. It is not needed for normal launches after installation. ChromeOS may take a short moment to refresh its Linux app list; if Jarvis does not appear immediately, close and reopen the launcher or restart the Linux environment.

## First launch requirements

Jarvis uses the Linux environment's Python 3.10+ runtime and a local Ollama installation. These are separate prerequisites; the package does not bundle Ollama or model weights.

- Python 3.10 or newer must be available in the Linux environment.
- Ollama must be installed and running locally.
- Pull the default model once:

  ```bash
  ollama pull qwen2.5-coder:1.5b
  ```

When launched, Jarvis starts its local worker and web service, then opens **http://127.0.0.1:8765** in your browser. The service binds only to loopback; do not expose it to a network.

## Stop Jarvis

Use the **Stop Jarvis Desktop** entry in the Linux apps group, or run:

```bash
jarvis-stop
```

Task data and generated workspace files are stored under `~/.local/share/jarvis/`; logs and the process ID are stored under `~/.local/state/jarvis/`.

## Portable AppImage (other Linux desktops)

1. Download **Jarvis-Desktop_VERSION-x86_64.AppImage** from GitHub Releases.
2. Enable **Allow executing file as a program** in the file's Properties if needed.
3. Double-click the file to launch it.

AppImage requires FUSE support and executable-file permission. ChromeOS does not guarantee AppImage double-click support, so the Debian package is the recommended Chromebook route.

## Requirements and scope

- Current release packages target x86_64 / amd64 Linux. ARM Chromebooks and Windows/macOS are not supported by these Linux builds.
- Python 3.10+ and Ollama are separate prerequisites; neither is bundled.
- No paid API or cloud service is used.
- Writable queue and workspace data remain in the user's home directory across upgrades.
