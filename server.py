"""Small stdio MCP server for the pinned 2025-06-18 protocol."""

import json
import sys

from scanner import Scanner


PROTOCOL_VERSION = "2025-06-18"
MAX_LINE = 64 * 1024

TABLE_SCHEMA = {
    "type": "object",
    "properties": {"table": {"type": "string"}},
    "required": ["table"],
    "additionalProperties": False,
}
EMPTY_SCHEMA = {"type": "object", "properties": {}, "additionalProperties": False}
TOOLS = [
    {
        "name": "list_tables",
        "description": "List the tables in the synthetic reading-log database.",
        "inputSchema": EMPTY_SCHEMA,
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "describe_table",
        "description": "Inspect column, primary-key, foreign-key and index metadata.",
        "inputSchema": TABLE_SCHEMA,
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "schema_map",
        "description": "Return table names and their foreign-key relationships.",
        "inputSchema": EMPTY_SCHEMA,
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


def success(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def failure(request_id, code, message):
    return {
        "jsonrpc": "2.0", "id": request_id,
        "error": {"code": code, "message": message},
    }


def tool_result(value, is_error=False):
    text = value if is_error else json.dumps(value, indent=2, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


class Session:
    def __init__(self, scanner):
        self.scanner = scanner
        self.phase = "new"

    def handle(self, message):
        if not isinstance(message, dict):
            return failure(None, -32600, "Invalid Request")
        if message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return failure(None, -32600, "Invalid Request")
        request_id = message.get("id")
        method = message["method"]
        if "id" not in message:
            if method == "notifications/initialized" and self.phase == "initializing":
                self.phase = "ready"
            return None
        if type(request_id) not in (str, int):
            return failure(None, -32600, "Invalid Request")

        params = message.get("params", {})
        if not isinstance(params, dict):
            return failure(request_id, -32602, "Invalid params")

        if method == "ping":
            return success(request_id, {})
        if method == "initialize":
            if self.phase != "new":
                return failure(request_id, -32600, "Already initialized")
            info = params.get("clientInfo")
            if (not isinstance(params.get("protocolVersion"), str)
                    or not isinstance(params.get("capabilities"), dict)
                    or not isinstance(info, dict)
                    or not isinstance(info.get("name"), str)
                    or not isinstance(info.get("version"), str)):
                return failure(request_id, -32602, "Invalid initialization parameters")
            self.phase = "initializing"
            return success(request_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "mcp-database-scanner", "version": "0.1.0"},
            })

        if self.phase != "ready":
            return failure(request_id, -32000, "Initialize the session first")
        if method == "tools/list":
            if set(params) - {"_meta"}:
                return failure(request_id, -32602, "No pagination cursor is supported")
            return success(request_id, {"tools": TOOLS})
        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments", {})
            if set(params) - {"name", "arguments", "_meta"} or not isinstance(arguments, dict):
                return failure(request_id, -32602, "Invalid tool parameters")
            if name not in [tool["name"] for tool in TOOLS]:
                return failure(request_id, -32602, "Unknown tool")
            if name == "describe_table":
                if set(arguments) != {"table"} or not isinstance(arguments["table"], str):
                    return failure(request_id, -32602, "Expected a single table name")
            elif arguments:
                return failure(request_id, -32602, "Tool does not accept arguments")

            try:
                if name == "list_tables":
                    result = self.scanner.list_tables()
                elif name == "describe_table":
                    result = self.scanner.describe_table(arguments["table"])
                else:
                    result = self.scanner.schema_map()
            except ValueError as error:
                return success(request_id, tool_result(str(error), is_error=True))
            return success(request_id, tool_result(result))

        return failure(request_id, -32601, "Method not found")


def reject_constant(value):
    raise ValueError("JSON does not support non-finite constants")


def serve(source, sink):
    scanner = Scanner()
    session = Session(scanner)
    try:
        while line := source.readline(MAX_LINE + 1):
            if len(line) > MAX_LINE:
                # Discard the rest of the oversized frame in bounded chunks.
                while line and not line.endswith(b"\n"):
                    line = source.readline(MAX_LINE + 1)
                response = failure(None, -32700, "Message exceeds size limit")
            else:
                try:
                    response = session.handle(json.loads(line.decode("utf-8"), parse_constant=reject_constant))
                except (UnicodeDecodeError, ValueError, RecursionError):
                    response = failure(None, -32700, "Parse error")
            if response is not None:
                sink.write((json.dumps(response, ensure_ascii=True) + "\n").encode("utf-8"))
                sink.flush()
    finally:
        scanner.close()


if __name__ == "__main__":
    serve(sys.stdin.buffer, sys.stdout.buffer)
