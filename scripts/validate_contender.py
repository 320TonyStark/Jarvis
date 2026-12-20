#!/usr/bin/env python3
"""Validate a generated contender package without executing its code."""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

REQUIRED = (
    "CONCEPT.md", "DESIGN.md", "index.html", "src/main.js", "src/style.css",
    "README.md", "TEST_PLAN.md", "PLAYTEST_REPORT.md", "PEER_REVIEW.md", "REVISION_LOG.md",
)
MAX_FILE_BYTES = 40000
MAX_TOTAL_BYTES = 120000
REMOTE_OR_EXECUTION_PATTERNS = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"\bfetch\s*\(", re.IGNORECASE),
    re.compile(r"\bXMLHttpRequest\b", re.IGNORECASE),
    re.compile(r"\bWebSocket\s*\(", re.IGNORECASE),
)
PLACEHOLDER_PATTERNS = (
    re.compile(r"\b(?:TODO|FIXME|TBD|placeholder|not implemented)\b", re.IGNORECASE),
    re.compile(r"handle player input|check for collisions", re.IGNORECASE),
)
INPUT_LISTENER = re.compile(
    r"""addEventListener\s*\(\s*['"](?:keydown|keyup|click|pointerdown|pointerup|touchstart|touchend|mousedown|mouseup)['"]""",
    re.IGNORECASE,
)
INLINE_INPUT_HANDLER = re.compile(r"\bon(?:click|keydown|keyup|pointerdown)\s*=", re.IGNORECASE)
EMPTY_FUNCTION = re.compile(
    r"(?:function\s*[A-Za-z_$]*\s*\([^)]*\)|=>)\s*\{\s*\}",
    re.IGNORECASE,
)

def validate_contender(studio: str, root: str | Path = "game/contenders") -> list[str]:
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,40}", studio):
        raise ValueError("Invalid studio identifier")
    folder = Path(root) / studio
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError(f"Contender folder is missing or unsafe: {folder}")
    errors = []
    total = 0
    for relative in REQUIRED:
        path = folder / relative
        if path.is_symlink() or not path.is_file():
            errors.append(f"Missing required regular file: {relative}")
            continue
        data = path.read_bytes()
        if not data:
            errors.append(f"Required file is empty: {relative}")
        if len(data) > MAX_FILE_BYTES:
            errors.append(f"File exceeds 40 KB: {relative}")
        total += len(data)
    if total > MAX_TOTAL_BYTES:
        errors.append("Contender package exceeds 120 KB")
    html_path = folder / "index.html"
    html = ""
    if html_path.is_file():
        html = html_path.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"<script[^>]+src=[\"']src/main\.js[\"']", html, re.IGNORECASE):
            errors.append("index.html must load src/main.js")
        if not re.search(r"<link[^>]+href=[\"']src/style\.css[\"']", html, re.IGNORECASE):
            errors.append("index.html must load src/style.css")
    for relative in ("index.html", "src/main.js", "src/style.css"):
        path = folder / relative
        if not path.is_file():
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        for pattern in REMOTE_OR_EXECUTION_PATTERNS:
            if pattern.search(source):
                errors.append(f"External network dependency or request API is not allowed in {relative}: {pattern.pattern}")
        if relative == "src/main.js":
            for pattern in PLACEHOLDER_PATTERNS:
                if pattern.search(source):
                    errors.append(f"Unimplemented placeholder gameplay found in {relative}: {pattern.pattern}")
            uncommented = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.DOTALL)
            if EMPTY_FUNCTION.search(uncommented):
                errors.append("src/main.js contains an empty function or event handler.")
            if not INPUT_LISTENER.search(source) and not INLINE_INPUT_HANDLER.search(html):
                errors.append(
                    "The game must wire at least one real player-input event (keyboard, click, pointer, or touch)."
                )
    if errors:
        raise ValueError("\n".join(errors))
    return [str(folder / item) for item in REQUIRED]

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True, choices=(
        "direction", "engineering", "worldbuilding", "art", "gameplay",
        "ai", "audio", "economy", "qa", "performance",
    ))
    parser.add_argument("--root", default="game/contenders")
    args = parser.parse_args(argv)
    try:
        files = validate_contender(args.studio, args.root)
        print(f"PASS: {args.studio} contender has {len(files)} required files; no external runtime calls or obvious gameplay stubs found.")
        for file in files:
            print(file)
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
