# Jarvis Desktop release packaging

Each version release can include two x86_64 Linux assets:

- **Portable AppImage:** built by `.github/workflows/release-appimage.yml` and named `Jarvis-Desktop-VERSION-x86_64.AppImage`. It contains the Jarvis application source, static web UI, and launcher in one executable file. It uses the host's Python 3.10+ runtime and local Ollama installation; neither Ollama nor model weights are bundled.
- **Debian package:** built by `.github/workflows/release-deb.yml` and named `jarvis-desktop_VERSION_amd64.deb`. This remains available for compatible Debian-based Linux systems.

A tag push builds and attaches the corresponding asset to that GitHub Release. Both workflows also support manual dispatch with an existing release tag, so assets can be added to an already-published release without creating a new version. Pull requests build and upload short-lived CI artifacts but do not publish release assets.

The AppImage build assembles an AppDir, checks the launcher and Python source, and packages it with the upstream AppImage tooling. CI validates package structure; it does not prove compatibility with every Linux desktop or ChromeOS file-manager behavior. AppImage requires FUSE and executable-file permission. ChromeOS Crostini does not enable FUSE by default, and its Files app may not offer a double-click launch action for AppImages.

Both formats are local-first. They store writable task state and generated workspace files under the user's home directory. No paid API or cloud service is required.
