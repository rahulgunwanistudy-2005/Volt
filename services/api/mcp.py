"""Read-only MCP catalogue server over stdio."""

import json
import sys
from typing import Any

from qm.catalogue import FACTS, TOOLS
from qm.clock import SystemClock

LIST = {
    "name": "search_catalogue",
    "description": "Find Quartermaster catalogue tools and dated facts.",
    "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "additionalProperties": False},
    "annotations": {"readOnlyHint": True, "destructiveHint": False},
}


def dispatch(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    ident = message.get("id")
    params = message.get("params") or {}
    reply = {"jsonrpc": "2.0", "id": ident}
    if ident is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": "2025-06-18", "serverInfo": {"name": "Quartermaster", "version": "0.1.0"},
                  "capabilities": {"tools": {}}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [LIST]}
    elif method == "tools/call" and params.get("name") == LIST["name"]:
        needle = str((params.get("arguments") or {}).get("query", "")).casefold()
        today = SystemClock().today()
        rows = [
            {"tool": tool.model_dump(mode="json"),
             "facts": [f.model_dump(mode="json") | {"stale": f.stale(today)} for f in FACTS if f.tool == tool.id]}
            for tool in TOOLS.values() if needle in f"{tool.name} {tool.job}".casefold()
        ]
        result = {"content": [{"type": "text", "text": json.dumps(rows)}]}
    else:
        return reply | {"error": {"code": -32601, "message": "Method not found"}}
    return reply | {"result": result}


def main() -> None:
    for line in sys.stdin:
        try:
            payload = json.loads(line)
            response = dispatch(payload)
        except (ValueError, AttributeError, TypeError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
        if response is not None:
            print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
