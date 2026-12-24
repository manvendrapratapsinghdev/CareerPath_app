"""Tests for importing reviewed classifications with their UGC evidence."""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from import_verified_legacy_classifications import DEFAULT_DATABASE, ROOT, import_records  # noqa: E402

RELEASE_C = ROOT / "research/release_c_classifications.json"
UGC = {"verified": True, "list_name": "UGC list", "reference_id": "UGC 1",
       "source_url": "https://www.ugc.gov.in/", "checked_at": "2026-12-24"}


def record(institute_id: int, **changes: object) -> dict:
    return {"database_id": institute_id, "outcome": "classified", "group_code": "G8",
            "family_slug": "private_degree_college", "ownership": "private", "confidence": "high",
            "source_url": "https://college.example/", "evidence": "Official list", **changes}


class ImportClassificationsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.source = Path(folder.name) / "source.json"
        with sqlite3.connect(DEFAULT_DATABASE) as shipped, sqlite3.connect(self.path) as copy:
            shipped.backup(copy)
            copy.execute("DELETE FROM institute_classification WHERE institute_id IN (131, 577, 1110)")
        shipped.close()
        copy.close()

    def run_import(self, *records: dict) -> dict:
        self.source.write_text(json.dumps({"records": records}))
        return import_records(self.path, self.source, apply=True)

    def row(self, institute_id: int) -> tuple | None:
        db = sqlite3.connect(self.path)
        try:
            return db.execute("SELECT ownership, ugc_verified, ugc_reference_id, parent_institute_id "
                              "FROM institute_classification WHERE institute_id = ?", (institute_id,)).fetchone()
        finally:
            db.close()

    def test_a_private_row_needs_complete_positive_ugc_evidence(self) -> None:
        result = self.run_import(
            record(131), record(577, ugc=UGC),
            record(1110, group_code="G6", family_slug="govt_degree_college", ownership="state_govt"))
        self.assertEqual((result["imported"], result["blocked_private_or_trust"]), (2, 1))
        self.assertIsNone(self.row(131))
        self.assertEqual(self.row(577), ("private", 1, "UGC 1", None))
        self.assertEqual(self.row(1110), ("state_govt", None, None, None))
        for broken in ({"verified": False}, {"reference_id": ""}, {"source_url": "ugc.gov.in"}, {"checked_at": None}):
            self.assertEqual(self.run_import(record(131, ugc={**UGC, **broken}))["imported"], 0, broken)

    def test_an_unknown_parent_stops_the_import(self) -> None:
        for parent in (577, 999999):
            with self.assertRaisesRegex(ValueError, "parent_institute_id"):
                self.run_import(record(577, ugc=UGC, parent_institute_id=parent))
        self.assertIsNone(self.row(577))

    def test_the_release_file_matches_the_shipped_database(self) -> None:
        db = sqlite3.connect(f"file:{DEFAULT_DATABASE}?mode=ro", uri=True)
        self.addCleanup(db.close)
        stored = {row[0]: row[1:] for row in db.execute(
            "SELECT i.id, i.name, c.group_code, c.ugc_reference_id FROM institutes i "
            "JOIN institute_classification c ON c.institute_id = i.id")}
        for item in json.loads(RELEASE_C.read_text(encoding="utf-8"))["records"]:
            self.assertEqual(stored[item["database_id"]],
                             (item["name"], item["group_code"], item.get("ugc", {}).get("reference_id")))


if __name__ == "__main__":
    unittest.main()
