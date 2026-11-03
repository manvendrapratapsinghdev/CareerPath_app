import sqlite3
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tooling import leaf_coverage as lc  # noqa: E402

SCHEMA = [
    "CREATE TABLE career_nodes (id INTEGER PRIMARY KEY, parent_id INTEGER, name TEXT)",
    "CREATE TABLE books (id INTEGER PRIMARY KEY)",
    "CREATE TABLE institutes (id INTEGER PRIMARY KEY, name TEXT, source_id TEXT)",
    "CREATE TABLE job_sectors (id INTEGER PRIMARY KEY)",
    "CREATE TABLE institute_classification (institute_id INTEGER PRIMARY KEY)",
    "CREATE TABLE node_books (node_id INTEGER, book_id INTEGER)",
    "CREATE TABLE node_institutes (node_id INTEGER, institute_id INTEGER)",
    "CREATE TABLE node_job_sectors (node_id INTEGER, job_sector_id INTEGER)",
]


def tiny_database() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    for statement in SCHEMA:
        con.execute(statement)
    # Root 1 has leaves 2 and 3; leaf 2 and leaf 3 share the same book list.
    con.executemany("INSERT INTO career_nodes VALUES (?, ?, ?)", [(1, None, "root"), (2, 1, "a"), (3, 1, "b")])
    con.executemany("INSERT INTO institutes VALUES (?, ?, ?)",
                    [(10, "Researched Uni", "src-1"), (11, "Legacy Uni", None), (12, "Other Legacy", None)])
    con.execute("INSERT INTO institute_classification VALUES (11)")
    con.executemany("INSERT INTO node_books VALUES (?, ?)", [(2, 1), (2, 2), (3, 1), (3, 2), (1, 9)])
    con.executemany("INSERT INTO node_institutes VALUES (?, ?)", [(2, 10), (2, 11), (3, 12)])
    con.executemany("INSERT INTO node_job_sectors VALUES (?, ?)", [(2, 1), (3, 2)])
    return con


class LeafCoverageTests(unittest.TestCase):
    def test_only_leaves_are_counted(self):
        self.assertEqual(sorted(lc.leaf_ids(tiny_database())), [2, 3])

    def test_shared_lists_and_link_provenance_are_reported(self):
        text = lc.report(tiny_database())
        self.assertIn("# Leaf coverage (2 leaf nodes)", text)
        # Both leaves share one book list: 2 leaves share, group of 2, 1 distinct list.
        self.assertIn("| books | 2 | 2 | 2 | 1 | 2 | 2 |", text)
        self.assertIn("institute researched by agents | 1", text)
        self.assertIn("legacy institute, later classified | 1", text)
        self.assertIn("legacy institute, not classified | 1", text)

    def test_bundled_database_report_runs_read_only(self):
        database = REPO_ROOT / "assets/data/career_path.db"
        if not database.exists():
            self.skipTest("bundled database not present")
        con = lc.connect_readonly(database)
        try:
            self.assertIn("Leaf coverage", lc.report(con))
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
