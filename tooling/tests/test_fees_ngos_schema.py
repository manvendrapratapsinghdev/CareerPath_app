"""Tests for the fee, NGO and scholarship tables."""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from fees_ngos_schema import TABLES, apply  # noqa: E402

FEE = {
    "course_id": 1, "academic_year": "2025-26", "fee_type": "tuition", "amount_inr": 50000,
    "per": "year", "source_url": "https://example.edu/fees", "source_kind": "institute",
    "verified_at": "2026-11-02", "confidence": "high",
}


def _database() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE institutes (id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE institute_courses (id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE career_nodes (id INTEGER PRIMARY KEY, name TEXT);
        INSERT INTO institutes VALUES (1, 'Test College');
        INSERT INTO institute_courses VALUES (1, 'B.Tech');
        INSERT INTO career_nodes VALUES (1, 'Engineering');
        """
    )
    apply(connection)
    return connection


def _insert(connection: sqlite3.Connection, table: str, row: dict) -> None:
    columns = ", ".join(row)
    marks = ", ".join("?" * len(row))
    connection.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", list(row.values()))


class FeesNgosSchemaTest(unittest.TestCase):
    def test_creates_all_tables_once_and_rerun_is_a_no_op(self) -> None:
        connection = sqlite3.connect(":memory:")
        self.assertEqual(apply(connection), list(TABLES))
        self.assertEqual(apply(connection), [])

    def test_accepts_a_valid_fee_and_defaults_category(self) -> None:
        connection = _database()
        _insert(connection, "course_fees", FEE)
        self.assertEqual(
            connection.execute("SELECT category, seat_type FROM course_fees").fetchone(), ("all", "")
        )

    def test_rejects_fee_without_source_or_with_bad_values(self) -> None:
        connection = _database()
        bad_rows = [
            {**FEE, "source_url": ""},
            {**FEE, "amount_inr": -1},
            {**FEE, "academic_year": "2025"},
            {**FEE, "fee_type": "donation"},
            {**FEE, "source_kind": "aggregator"},
            {**FEE, "confidence": "guess"},
            {**FEE, "course_id": 999},  # no such course
        ]
        for row in bad_rows:
            with self.subTest(row=row), self.assertRaises(sqlite3.IntegrityError):
                _insert(connection, "course_fees", row)

    def test_same_fee_cannot_be_stored_twice(self) -> None:
        connection = _database()
        _insert(connection, "course_fees", FEE)
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "course_fees", FEE)
        # A different category is a different fee.
        _insert(connection, "course_fees", {**FEE, "category": "sc", "amount_inr": 0})

    def test_deleting_a_course_removes_its_fees(self) -> None:
        connection = _database()
        _insert(connection, "course_fees", FEE)
        connection.execute("DELETE FROM institute_courses WHERE id = 1")
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM course_fees").fetchone()[0], 0)

    def test_label_tells_apart_fees_of_the_same_type_and_term_is_a_unit(self) -> None:
        connection = _database()
        _insert(connection, "course_fees", {**FEE, "per": "term"})
        _insert(connection, "course_fees", {**FEE, "label": "registration"})
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "course_fees", {**FEE, "label": "registration"})

        hostel = {
            "institute_id": 1, "academic_year": "2025-26", "fee_type": "other", "amount_inr": 2500,
            "per": "term", "source_url": "https://example.edu/h", "source_kind": "institute",
            "verified_at": "2026-11-02", "confidence": "high", "label": "electricity and water",
        }
        _insert(connection, "institute_fees", hostel)
        _insert(connection, "institute_fees", {**hostel, "label": "mess deposit", "amount_inr": 9000})
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "institute_fees", hostel)
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "institute_fees", {**hostel, "per": "decade", "label": "x"})

    def test_institute_fee_rules(self) -> None:
        connection = _database()
        row = {
            "institute_id": 1, "academic_year": "2025-26", "fee_type": "hostel", "amount_inr": 3000,
            "per": "month", "source_url": "https://example.edu/hostel", "source_kind": "institute",
            "verified_at": "2026-11-02", "confidence": "medium",
        }
        _insert(connection, "institute_fees", row)
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "institute_fees", row)
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "institute_fees", {**row, "fee_type": "tuition"})

    def test_ngo_registration_id_is_unique_but_optional(self) -> None:
        connection = _database()
        ngo = {
            "slug": "a", "name": "A Foundation", "kind": "scholarship", "registration_id": "DL/2020/1",
            "source_url": "https://ngodarpan.gov.in/", "verified_at": "2026-11-02", "confidence": "high",
        }
        _insert(connection, "ngos", ngo)
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "ngos", {**ngo, "slug": "b"})
        # Two NGOs without a registration id are fine.
        _insert(connection, "ngos", {**ngo, "slug": "c", "registration_id": None})
        _insert(connection, "ngos", {**ngo, "slug": "d", "registration_id": None})
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "ngos", {**ngo, "slug": "e", "registration_id": None, "kind": "charity"})

    def test_programme_links_to_career_nodes_and_cascades(self) -> None:
        connection = _database()
        _insert(connection, "ngos", {
            "slug": "a", "name": "A", "kind": "mixed", "source_url": "https://example.org",
            "verified_at": "2026-11-02", "confidence": "high",
        })
        _insert(connection, "ngo_programmes", {
            "ngo_id": 1, "name": "Merit scholarship", "type": "scholarship",
            "source_url": "https://example.org/p", "verified_at": "2026-11-02",
        })
        _insert(connection, "ngo_programme_career_nodes", {"programme_id": 1, "node_id": 1})
        with self.assertRaises(sqlite3.IntegrityError):
            _insert(connection, "ngo_programme_career_nodes", {"programme_id": 1, "node_id": 99})
        connection.execute("DELETE FROM ngos WHERE id = 1")
        for table in ("ngo_programmes", "ngo_programme_career_nodes"):
            self.assertEqual(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)

    def test_foreign_key_check_is_clean_on_empty_schema(self) -> None:
        self.assertEqual(_database().execute("PRAGMA foreign_key_check").fetchall(), [])


if __name__ == "__main__":
    unittest.main()
