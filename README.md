# MCP Database Scanner

A small read-only MCP server that exposes database metadata rather than table contents. It uses Python's standard library and an in-memory SQLite reading-log database, so nothing needs to be installed or configured.

## Run it

Requires Python 3.9+ with SQLite 3.16 or newer.

```sh
python3 demo.py
python3 -m unittest -v
```

The demo launches the server as a subprocess, negotiates the MCP protocol, discovers its tools, then requests the schema and the metadata for the books table.

## Available tools

| Tool | Input | Result |
| --- | --- | --- |
| `list_tables` | None | Table names |
| `describe_table` | `{"table": "books"}` | Columns, primary keys, foreign keys, and indexes |
| `schema_map` | None | Tables and relationships |

Sample relationship map:

```mermaid
erDiagram
  GENRES ||--o{ BOOKS : categorizes
  BOOKS ||--o{ READING_SESSIONS : records
```

Each table and all sample records are invented for this project. No credential, network connection, or external database file is used.

## MCP client setup

For a client that supports the **2025-06-18** protocol revision and stdio transport, configure the server command as `python3`, with the absolute path to this repository's `server.py` as its sole argument. The exact configuration format depends on the client.

The included demo is tested against the server over actual standard input/output. This project implements a small subset of the pinned revision (initialization, ping, tool discovery and invocation); other revisions, resources, prompts, HTTP transport and SDK-specific compatibility are outside scope.

- [Architecture](ARCHITECTURE.md)
- [Security notes](SECURITY.md)
- [MCP protocol specification (2025-06-18)](https://modelcontextprotocol.io/specification/2025-06-18)

Independent educational implementation; not an employer's source code, database schema, or production integration.
