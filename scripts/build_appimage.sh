#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VERSION="${1:-0.0.0}"
OUT_DIR="${2:-$ROOT/dist}"
APPIMAGETOOL="${APPIMAGETOOL:-appimagetool}"

case "$VERSION" in
  *[!0-9A-Za-z.+:~_-]*|'') echo "Invalid AppImage version: $VERSION" >&2; exit 2 ;;
esac
command -v "$APPIMAGETOOL" >/dev/null 2>&1 || {
  echo "appimagetool is required (set APPIMAGETOOL to its executable path)." >&2
  exit 2
}

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT INT TERM
APPDIR="$TMP/Jarvis.AppDir"
mkdir -p "$APPDIR/usr/lib/jarvis" "$APPDIR/usr/bin" \
  "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/scalable/apps"

tar -C "$ROOT" --exclude='*.sqlite3' --exclude='*.sqlite3-*' \
  --exclude='__pycache__' --exclude='*.pyc' -cf - orchestration desktop intelligence shared-memory README.md ENGINE_DECISION.md GAME_FACTORY_PLAN.md AI_GAME_FACTORY_CONTENT_POLICY.md | \
  tar -C "$APPDIR/usr/lib/jarvis" -xf -

install -m 0755 "$ROOT/packaging/jarvis-appimage" "$APPDIR/usr/bin/jarvis-appimage"
install -m 0755 "$ROOT/packaging/AppRun" "$APPDIR/AppRun"
install -m 0644 "$ROOT/desktop/icon.svg" "$APPDIR/jarvis.svg"
install -m 0644 "$ROOT/desktop/icon.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/jarvis.svg"
cat > "$APPDIR/usr/share/applications/jarvis.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Jarvis Desktop
Comment=Local-first AI task workshop
Exec=AppRun
Icon=jarvis
Categories=Development;Utility;
Terminal=false
EOF
printf '%s\n' "$VERSION" > "$APPDIR/VERSION"
cp "$APPDIR/usr/share/applications/jarvis.desktop" "$APPDIR/jarvis.desktop"
if command -v desktop-file-validate >/dev/null 2>&1; then
  desktop-file-validate "$APPDIR/usr/share/applications/jarvis.desktop"
fi
"$APPDIR/AppRun" --self-test

mkdir -p "$OUT_DIR"
OUTPUT="$OUT_DIR/Jarvis-Desktop-$VERSION-x86_64.AppImage"
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$OUTPUT"
chmod 0755 "$OUTPUT"
echo "Built $OUTPUT"
