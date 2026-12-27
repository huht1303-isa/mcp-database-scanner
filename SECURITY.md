# Security notes

This is a local, synthetic research and learning demo. It is not intended to serve requests from a network or to be pointed at production systems.

- The only database is a hardcoded in-memory fixture; no external file or connection string is accepted.
- SQLite query-only mode is enabled after initialization. The public tools expose fixed metadata operations, not row queries or arbitrary SQL.
- Table names are validated, and metadata lookups use bound parameters.
- Tool arguments are checked against allowed fields; oversized or malformed protocol messages are rejected.
- Do not add real schemas, metadata, dumps, passwords, connection strings or production configuration to this repository.

Schema information itself can be confidential in a real system, even without row data. Any extension to real databases would need separate access control, authorization, filtering and operational security review. The local subprocess transport does not provide an authentication layer.
