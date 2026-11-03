"""Tests for the fee batch loader."""

from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from audit_database import audit  # noqa: E402
from load_fee_batch import BatchError, load_batch, validate_file  # noqa: E402
from load_family_batch import DEFAULT_DATABASE  # noqa: E402


class LoadFeeBatchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        db = sqlite3.connect(self.db_path)
        # IIT Jodhpur has courses and an official website in the shipped DB.
        self.institute_id, self.name, self.site = db.execute(
            "select id, name, website from institutes where name like 'Indian Institute of Technology Jodhpur%'"
        ).fetchone()
        self.course_id = db.execute("select id from institute_courses where institute_id = ? order by id",
                                    (self.institute_id,)).fetchone()[0]
        db.close()
        host = self.site.split("//")[1].split("/")[0].removeprefix("www.")
        self.fee = {
            "course_id": str(self.course_id), "academic_year": "2025-26", "fee_type": "tuition",
            "amount_inr": 125000, "per": "semester", "category": "all", "seat_type": "",
            "source_url": f"https://{host}/fees.pdf", "source_kind": "institute", "notes": None,
            "evidence": "Tuition fee Rs. 125000 per semester",
        }
        self.hostel = {
            "academic_year": "2025-26", "fee_type": "hostel", "amount_inr": 3000, "per": "month",
            "source_url": f"https://{host}/hostel", "source_kind": "institute", "notes": None,
            "evidence": "Hostel rent 3000 per month",
        }

    def _payload(self, **changes) -> dict:
        payload = {"institute_id": self.institute_id, "institute_name": self.name, "official_domains": [],
                   "course_fees": [self.fee], "institute_fees": [self.hostel], "agent_notes": []}
        payload.update(changes)
        return payload

    def _file(self, payload: dict, name: str = "a.json") -> Path:
        path = self.root / name
        path.write_text(json.dumps(payload))
        return path

    def _counts(self) -> tuple[int, int]:
        db = sqlite3.connect(self.db_path)
        try:
            return tuple(db.execute(f"select count(*) from {t}").fetchone()[0]
                         for t in ("course_fees", "institute_fees"))
        except sqlite3.OperationalError:
            return (-1, -1)  # tables do not exist
        finally:
            db.close()

    def test_dry_run_writes_nothing_and_write_loads_rows(self) -> None:
        path = self._file(self._payload())
        result = load_batch([path], self.db_path, write=False)
        self.assertEqual((result["course_fees"], result["institute_fees"], result["written"]), (1, 1, False))
        self.assertEqual(self._counts(), (-1, -1), "a dry run must not even create the tables")

        load_batch([path], self.db_path, write=True)
        self.assertEqual(self._counts(), (1, 1))

    def test_reloading_replaces_the_row_instead_of_duplicating(self) -> None:
        load_batch([self._file(self._payload())], self.db_path, write=True)
        changed = self._payload(course_fees=[{**self.fee, "amount_inr": 130000}])
        load_batch([self._file(changed)], self.db_path, write=True)
        db = sqlite3.connect(self.db_path)
        self.assertEqual(db.execute("select count(*), max(amount_inr) from course_fees").fetchone(), (1, 130000))

    def test_confidence_defaults_and_can_be_set_per_fee(self) -> None:
        payload = self._payload(institute_fees=[{**self.hostel, "confidence": "high"}])
        load_batch([self._file(payload)], self.db_path, write=True, default_confidence="low")
        db = sqlite3.connect(self.db_path)
        self.assertEqual(db.execute("select confidence from course_fees").fetchone()[0], "low")
        self.assertEqual(db.execute("select confidence from institute_fees").fetchone()[0], "high")

    def test_min_confidence_keeps_unverified_fees_out_of_the_database(self) -> None:
        payload = self._payload(
            course_fees=[{**self.fee, "confidence": "high"},
                         {**self.fee, "fee_type": "exam", "confidence": "low"}],
            institute_fees=[{**self.hostel, "confidence": "medium"}])
        result = load_batch([self._file(payload)], self.db_path, write=True, min_confidence="high")
        self.assertEqual((result["course_fees"], result["institute_fees"], result["skipped_below_floor"]),
                         (1, 0, 2))
        self.assertEqual(self._counts(), (1, 0))

        result = load_batch([self._file(payload)], self.db_path, write=True, min_confidence="medium")
        self.assertEqual(self._counts(), (1, 1))

    def test_invalid_fees_block_the_whole_batch(self) -> None:
        good = self._file(self._payload(), "good.json")
        bad_cases = {
            "no evidence": {**self.fee, "evidence": " "},
            "aggregator": {**self.fee, "source_url": "https://www.shiksha.com/x", "source_kind": "regulator"},
            "off-site institute fee": {**self.fee, "source_url": "https://random-blog.org/fees"},
            "unknown course": {**self.fee, "course_id": "999999999"},
            "bad year": {**self.fee, "academic_year": "2025-99"},
            "negative": {**self.fee, "amount_inr": -1},
            "bad confidence": {**self.fee, "confidence": "certain"},
        }
        for label, fee in bad_cases.items():
            with self.subTest(label):
                bad = self._file(self._payload(course_fees=[fee]), "bad.json")
                with self.assertRaises(BatchError) as caught:
                    load_batch([good, bad], self.db_path, write=True)
                self.assertIn("bad.json", str(caught.exception))
                self.assertEqual(self._counts(), (-1, -1), "the good file must not be loaded either")

    def test_labelled_fees_of_one_type_load_side_by_side(self) -> None:
        other = {**self.hostel, "fee_type": "other", "per": "term"}
        fees = [{**other, "label": "electricity and water", "amount_inr": 2500},
                {**other, "label": "mess deposit", "amount_inr": 9000, "evidence": "mess deposit 9000"}]
        sheet = self.root / "sheet.csv"
        load_batch([self._file(self._payload(institute_fees=fees))], self.db_path, write=True, sheet=sheet)
        db = sqlite3.connect(self.db_path)
        self.assertEqual(db.execute("select label, amount_inr from institute_fees order by amount_inr").fetchall(),
                         [("electricity and water", 2500), ("mess deposit", 9000)])
        with sheet.open(newline="", encoding="utf-8") as handle:
            self.assertIn("mess deposit", [r["label"] for r in csv.DictReader(handle)])

    def test_unknown_institute_and_duplicates_are_reported(self) -> None:
        db = sqlite3.connect(self.db_path)
        self.assertEqual(validate_file(db, self._payload(institute_id=-5)), ["unknown institute_id -5"])
        errors = validate_file(db, self._payload(course_fees=[self.fee, self.fee]))
        self.assertTrue(any("duplicate" in e for e in errors))

    def test_writes_a_verification_sheet_with_course_names_and_evidence(self) -> None:
        sheet = self.root / "sheet.csv"
        load_batch([self._file(self._payload())], self.db_path, write=False, sheet=sheet)
        with sheet.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["kind"] for r in rows], ["course", "institute"])
        self.assertTrue(rows[0]["course_name"])
        self.assertEqual(rows[1]["evidence"], "Hostel rent 3000 per month")

    def test_loaded_data_passes_the_audit(self) -> None:
        load_batch([self._file(self._payload())], self.db_path, write=True, default_confidence="high")
        findings, unchanged = audit(self.db_path, self.root / "audit",
                                    REPO_ROOT / "docs/context/VOICE_AGENT_CONTEXT.md", REPO_ROOT / "lib")
        self.assertTrue(unchanged)
        problems = {f.id: f.rows for f in findings if f.id in {"I1", "I2", "F1", "F2", "F3", "F4", "F10"} and f.rows}
        self.assertEqual(problems, {})


if __name__ == "__main__":
    unittest.main()
