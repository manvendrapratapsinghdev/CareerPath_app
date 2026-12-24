"""Tests for hiding the coaching and training centres."""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hide_training_centres import DEFAULT_DATABASE, DEFAULT_SOURCE, SHOWN, hide, load_records  # noqa: E402
from load_family_batch import BatchError  # noqa: E402


class HideTrainingCentresTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.records = load_records(DEFAULT_SOURCE)
        self.centres = [r["database_id"] for r in self.records if r.get("group_code") == "G10b"]
        # Back to the state before the first run; 470 was hidden earlier.
        self.db.executemany("DELETE FROM institute_classification WHERE institute_id = ?",
                            [(i,) for i in self.centres if i != 470])

    def test_hides_all_but_the_four_kept_and_a_rerun_changes_nothing(self) -> None:
        hidden = hide(self.db, self.records)
        self.assertEqual(len(hidden), 37)
        self.assertEqual(set(hidden), set(self.centres) - SHOWN - {470})
        self.assertEqual(self.db.execute(
            "SELECT DISTINCT group_code, listed, ownership FROM institute_classification "
            f"WHERE institute_id IN ({','.join(map(str, hidden))})").fetchall(), [("G10b", 0, None)])
        self.assertEqual(hide(self.db, self.records), [])

    def test_a_different_institute_under_the_id_stops_the_run(self) -> None:
        self.db.execute("UPDATE institutes SET name = 'Another college' WHERE id = 14")
        with self.assertRaises(BatchError):
            hide(self.db, self.records)

    def test_a_centre_classified_as_something_else_stops_the_run(self) -> None:
        self.db.execute("INSERT INTO institute_classification (institute_id, group_code, confidence) "
                        "VALUES (14, 'G2', 'high')")
        with self.assertRaises(BatchError):
            hide(self.db, self.records)


if __name__ == "__main__":
    unittest.main()
