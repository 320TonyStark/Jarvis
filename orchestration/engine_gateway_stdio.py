#!/usr/bin/env python3
"""Local stdio transport for the Jarvis engine MCP gateway.

Use this with a trusted local MCP client such as the ChatGPT desktop app's
MCP configuration. It shares the same allowlisted tools as engine_gateway.py.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from orchestration.engine_gateway import EngineGateway


def serve(gateway: EngineGateway, stdin: Any = sys.stdin, stdout: Any = sys.stdout) -> int:
    while True:
        raw = stdin.buffer.readline(1_000_001) if hasattr(stdin, "buffer") else stdin.readline(1_000_001)
        if not raw:
            return 0
        if len(raw) > 1_000_000:
            return 2
        try:
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            message = json.loads(raw)
            response = gateway.handle(message)
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": "Parse error"}}
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False, allow_nan=False) + "\n")
            stdout.flush()


def main() -> int:
    # stdio is a local process boundary; do not print diagnostics to stdout.
    return serve(EngineGateway())


if __name__ == "__main__":
    raise SystemExit(main())
