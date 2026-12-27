# Architecture

```mermaid
flowchart LR
    A["Local MCP client"] <-->|"JSON-RPC / stdio"| B["Session and tool router"]
    B --> C["Metadata scanner"]
    C --> D["Read-only SQLite fixture"]
```

## Modules

- `scanner.py` constructs the synthetic schema and exposes three scanner methods.
- `server.py` handles newline-delimited JSON-RPC, session state, validation and tool dispatch.
- `demo.py` is a small local client used to exercise the same subprocess interface available to an MCP client.

## Data access

The database connection is created in memory. Table discovery uses SQLite's schema catalog; column, foreign-key and index details come from SQLite's table-valued PRAGMA functions. Names in metadata lookups are bound parameters, not SQL fragments. The scanner also checks table names against the discovered table list.

The response contains metadata only. Column metadata reports the explicit NOT NULL flag (`not_null_declared`), separately from the primary-key position. This avoids implying that SQLite's PRAGMA flag captures every primary-key nullability rule.

Schema mapping walks each table's foreign-key relationships. The fixture is small, and no general-purpose SQL or database path is accepted.

## Protocol boundary

The server pins the 2025-06-18 revision and advertises only tools. It accepts initialization, the initialized notification, ping, tool discovery and tool calls. It reads UTF-8 newline-delimited messages and responds on stdout; notifications do not receive responses.

Each input frame is limited to 64 KiB, and invalid frames are rejected. Large frames are discarded in bounded chunks. The server never dispatches a caller-provided function name directly; it uses three fixed tool handlers.

The demo is deliberately not a general-purpose database connector. It has no concurrent request handling, pagination, remote transport, credential management or persistent data.
