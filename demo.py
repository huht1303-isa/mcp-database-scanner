"""Exercise the actual stdio server with a tiny local client."""

import json
from pathlib import Path
import subprocess
import sys


def transcript():
    messages = [
        {"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "local-demo", "version": "0.1"},
        }},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {"name": "schema_map"}},
        {"id": 4, "method": "tools/call", "params": {
            "name": "describe_table", "arguments": {"table": "books"},
        }},
    ]
    request = "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in messages)
    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("server.py"))],
        input=request, text=True, capture_output=True, check=True, timeout=10,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


if __name__ == "__main__":
    for response in transcript():
        if "error" in response:
            raise RuntimeError(response["error"])
        result = response["result"]
        if "content" in result:
            print(result["content"][0]["text"])
        elif "tools" in result:
            print("Tools:", ", ".join(tool["name"] for tool in result["tools"]))
        else:
            print("Protocol:", result["protocolVersion"])
