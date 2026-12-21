#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VERSION="${1:-0.0.0}"
case "$VERSION" in
  *[!0-9A-Za-z.+:~_-]*|'') echo "Invalid Debian package version: $VERSION" >&2; exit 2 ;;
esac
command -v dpkg-deb >/dev/null 2>&1 || { echo "dpkg-deb is required to build the installer." >&2; exit 2; }
OUT_DIR="${2:-$ROOT/dist}"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT INT TERM
PKG="$TMP/jarvis-desktop"
mkdir -p "$PKG/DEBIAN" "$PKG/usr/lib/jarvis" "$PKG/usr/bin" \
  "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/scalable/apps"
tar -C "$ROOT" --exclude='*.sqlite3' --exclude='*.sqlite3-*' \
  --exclude='__pycache__' --exclude='*.pyc' -cf - orchestration desktop intelligence shared-memory README.md ENGINE_DECISION.md GAME_FACTORY_PLAN.md AI_GAME_FACTORY_CONTENT_POLICY.md | \
  tar -C "$PKG/usr/lib/jarvis" -xf -
install -m 0755 "$ROOT/packaging/jarvis-desktop" "$PKG/usr/bin/jarvis-desktop"
install -m 0755 "$ROOT/packaging/jarvis-stop" "$PKG/usr/bin/jarvis-stop"
install -m 0644 "$ROOT/packaging/jarvis.desktop" "$PKG/usr/share/applications/jarvis.desktop"
install -m 0644 "$ROOT/packaging/jarvis-stop.desktop" "$PKG/usr/share/applications/jarvis-stop.desktop"
install -m 0644 "$ROOT/desktop/icon.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/jarvis.svg"
cat > "$PKG/DEBIAN/control" <<EOF
Package: jarvis-desktop
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Maintainer: Jarvis Project
Description: Jarvis local-first AI desktop application
 Installable local desktop interface and Ollama task worker launcher.
Depends: python3 (>= 3.10), xdg-utils
EOF
mkdir -p "$OUT_DIR"
dpkg-deb --root-owner-group --build "$PKG" "$OUT_DIR/jarvis-desktop_${VERSION}_amd64.deb" >/dev/null
echo "Built $OUT_DIR/jarvis-desktop_${VERSION}_amd64.deb"
