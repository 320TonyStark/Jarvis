# Download and run Jarvis Desktop

Jarvis Desktop now has a portable x86_64 Linux AppImage, alongside the Debian package for systems that prefer package installation.

## Portable AppImage

1. Open the [Jarvis GitHub Releases](https://github.com/320TonyStark/Jarvis/releases) page.
2. Download **Jarvis-Desktop_VERSION-x86_64.AppImage** from the release assets. Do not download the source-code ZIP or TAR.GZ files.
3. Move the downloaded file into **Linux files** on ChromeOS, or keep it in a folder on another Linux desktop.
4. On a typical Linux desktop, open the file's Properties and enable **Allow executing file as a program** if needed, then double-click it.

### Chromebook / ChromeOS notes

ChromeOS runs Linux apps inside its Linux development environment (Crostini). It does not guarantee that downloaded AppImage files can be launched by double-clicking them. The Linux Files app may not offer a **Run with Linux** action for AppImages.

Also, AppImage uses FUSE to mount its bundled filesystem. The AppImage documentation notes that FUSE is not enabled out of the box in Crostini; it documents installing it with:

```bash
sudo apt install fuse
```

If ChromeOS does not offer a launch action, the file may also need its executable permission enabled and launched from the Linux terminal. These are ChromeOS/Linux restrictions, not a missing installer feature in Jarvis. We are not claiming one-click Chromebook support until it has been tested on ChromeOS.

## First launch requirements

The AppImage bundles the Jarvis application files and launcher, but it does not bundle the operating system's Python runtime, Ollama, or model weights.

- Python 3.10 or newer must be available in the Linux environment.
- Ollama must be installed and running locally.
- Pull the default model once:

```bash
ollama pull qwen2.5-coder:1.5b
```

When launched, Jarvis starts its local worker and web service, then opens **http://127.0.0.1:8765** in your browser. The service binds only to loopback; do not expose it to a network.

## Stop Jarvis

Run the same AppImage with the `--stop` argument:

```bash
./Jarvis-Desktop-VERSION-x86_64.AppImage --stop
```

Task data and generated workspace files are stored under `~/.local/share/jarvis/`; logs and the process ID are stored under `~/.local/state/jarvis/`.

## Debian package alternative

The release also provides **jarvis-desktop_VERSION_amd64.deb** for compatible Debian-based Linux systems. ChromeOS has deprecated the old graphical Files-app workflow for installing `.deb` packages; on ChromeOS, install the package through the Linux package manager instead.

## Requirements and scope

- x86_64 / amd64 Linux environment. ARM Chromebooks and Windows/macOS are not supported by these Linux builds.
- AppImage requires FUSE support and executable-file permission from the host environment.
- Python 3.10+ and Ollama are separate prerequisites; the AppImage does not bundle either or the model weights.
- No paid API or cloud service is used.
- Writable queue and workspace data remain in the user's home directory across AppImage upgrades.
