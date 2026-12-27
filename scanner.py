"""Metadata inspection of a synthetic, in-memory SQLite schema."""

import sqlite3


SCHEMA = """
CREATE TABLE genres (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE books (
    id INTEGER PRIMARY KEY,
    genre_id INTEGER NOT NULL REFERENCES genres(id),
    title TEXT NOT NULL,
    published_year INTEGER
);
CREATE TABLE reading_sessions (
    id INTEGER PRIMARY KEY,
    book_id INTEGER NOT NULL REFERENCES books(id),
    minutes INTEGER NOT NULL CHECK (minutes > 0)
);
CREATE INDEX idx_books_genre ON books(genre_id);
CREATE INDEX idx_sessions_book ON reading_sessions(book_id);

INSERT INTO genres VALUES (1, 'fiction');
INSERT INTO books VALUES (1, 1, 'Invented Example Book', 2020);
INSERT INTO reading_sessions VALUES (1, 1, 25);
"""


class Scanner:
    def __init__(self):
        self._db = sqlite3.connect(":memory:")
        self._db.row_factory = sqlite3.Row
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            self._db.executescript(SCHEMA)
            self._db.execute("PRAGMA query_only = ON")
        except Exception:
            self._db.close()
            raise

    def close(self):
        self._db.close()

    def _rows(self, statement, args=()):
        return [dict(row) for row in self._db.execute(statement, args)]

    def list_tables(self):
        return [
            row["name"]
            for row in self._rows(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND substr(name, 1, 7) != 'sqlite_' ORDER BY name"
            )
        ]

    def describe_table(self, table):
        if not isinstance(table, str) or table not in self.list_tables():
            raise ValueError("Unknown table; use list_tables to discover valid names")

        columns = self._rows(
            'SELECT name, type, "notnull" AS not_null_declared, pk AS primary_key_position '
            "FROM pragma_table_info(?) ORDER BY cid",
            (table,),
        )
        foreign_keys = self._rows(
            'SELECT id, seq, "from" AS source_column, '
            '"table" AS target_table, "to" AS target_column, on_delete, on_update '
            "FROM pragma_foreign_key_list(?) ORDER BY id, seq",
            (table,),
        )
        indexes = self._rows(
            'SELECT name, "unique" AS is_unique, origin, partial '
            "FROM pragma_index_list(?) ORDER BY name",
            (table,),
        )
        for index in indexes:
            index["columns"] = [
                row["name"] for row in self._rows(
                    "SELECT name FROM pragma_index_info(?) ORDER BY seqno",
                    (index["name"],),
                )
            ]
        return {
            "table": table,
            "columns": columns,
            "foreign_keys": foreign_keys,
            "indexes": indexes,
        }

    def schema_map(self):
        tables = self.list_tables()
        edges = []
        for table in tables:
            for key in self.describe_table(table)["foreign_keys"]:
                edges.append({
                    "source_table": table,
                    "source_column": key["source_column"],
                    "target_table": key["target_table"],
                    "target_column": key["target_column"],
                })
        return {"tables": tables, "relationships": edges}
