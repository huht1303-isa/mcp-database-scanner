import sqlite3
import unittest

from scanner import Scanner


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.scanner = Scanner()
        self.addCleanup(self.scanner.close)

    def test_table_names(self):
        self.assertEqual(self.scanner.list_tables(), ["books", "genres", "reading_sessions"])

    def test_primary_key(self):
        columns = self.scanner.describe_table("books")["columns"]
        self.assertEqual(columns[0]["primary_key_position"], 1)

    def test_foreign_key(self):
        keys = self.scanner.describe_table("books")["foreign_keys"]
        self.assertEqual(keys[0]["target_table"], "genres")
        self.assertEqual(keys[0]["source_column"], "genre_id")

    def test_indexes(self):
        indexes = self.scanner.describe_table("books")["indexes"]
        self.assertEqual(indexes[0]["name"], "idx_books_genre")
        self.assertEqual(indexes[0]["columns"], ["genre_id"])

    def test_relationship_map(self):
        edges = self.scanner.schema_map()["relationships"]
        self.assertIn({"source_table": "reading_sessions", "source_column": "book_id",
                       "target_table": "books", "target_column": "id"}, edges)

    def test_unknown_table_and_sql_are_rejected(self):
        for value in ["no_such_table", "books; DROP TABLE genres", "../../database"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.scanner.describe_table(value)
        self.assertEqual(len(self.scanner.list_tables()), 3)

    def test_metadata_does_not_expose_rows(self):
        self.assertNotIn("Invented Example Book", str(self.scanner.describe_table("books")))

    def test_connection_is_read_only_after_setup(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.scanner._db.execute("DELETE FROM books")
