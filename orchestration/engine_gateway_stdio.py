#!/usr/bin/env python3
"""Backward-compatible command alias for the Godot-only Jarvis MCP server.

New configurations should launch orchestration.mcp_server directly.
"""
from orchestration.mcp_server import main

if __name__ == "__main__":
    raise SystemExit(main())
