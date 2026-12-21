# Jarvis Desktop release packaging

A tagged version such as v1.0.0 triggers .github/workflows/release-deb.yml. GitHub Actions builds an x86_64 Debian package, inspects its contents, compiles the included Python sources, and attaches jarvis-desktop_1.0.0_amd64.deb to the GitHub Release for that tag.

Pull requests build and upload a short-lived CI artifact for package inspection but do not publish a release.

The package is local-first. It contains the Jarvis Python application and desktop launchers, not Ollama or model weights. The user installs Ollama and pulls the configured model separately. The package stores writable state under the user's home directory rather than inside the read-only system installation directory.
