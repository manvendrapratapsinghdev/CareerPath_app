"""Tests for the read-only database audit."""

from __future__ import annotations

import csv
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from audit_database import (  # noqa: E402
    audit, doc_counts, normalise, sha256, variant_key,
)
from load_family_batch import DEFAULT_DATABASE  # noqa: E402

CYRILLIC_U = "у"
DOC = REPO_ROOT / "docs/context/VOICE_AGENT_CONTEXT.md"
LIB = REPO_ROOT / "lib"


class HelperTests(unittest.TestCase):
    def test_normalise_folds_case_punctuation_and_accents(self) -> None:
        self.assertEqual(normalise("Park's  Textbook-of Café"), "parkstextbookofcafe")

    def test_variant_key_collapses_separators_like_course_levels(self) -> None:
        for raw in ("Full-time", "full_time", "FULL TIME"):
            self.assertEqual(variant_key(raw), "full time")

    def test_doc_counts_reads_thousands_separators(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "doc.md"
            doc.write_text("Row counts verified 2026: streams 3 · books 1 111 · institutes 951.\n### 8.1 x\n")
            self.assertEqual(doc_counts(doc), {"streams": 3, "books": 1111, "institutes": 951})


class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_path = Path(self.tmp.name) / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        self.out_dir = Path(self.tmp.name) / "audit"
        db = sqlite3.connect(self.db_path)
        db.executemany(
            "insert into institutes (name, city, website, state) values (?, ?, ?, ?)",
            [
                (f"Audit Test Institute Th{CYRILLIC_U}", "Nowhere", "www.no-scheme.example", "Atlantis"),
                ("Audit Test Twin", "Nowhere", None, "Rajasthan"),
                ("audit test  twin!", "Nowhere", None, "Rajasthan"),
            ],
        )
        db.commit()
        db.close()

    def _run(self):
        return audit(self.db_path, self.out_dir, DOC, LIB)

    def test_flags_seeded_defects_and_leaves_database_untouched(self) -> None:
        before = sha256(self.db_path)
        findings, unchanged = self._run()
        by_id = {f.id: f for f in findings}

        self.assertTrue(unchanged)
        self.assertEqual(sha256(self.db_path), before)
        self.assertTrue(any("Audit Test Institute" in d for _, d in by_id["Q6"].rows), "Cyrillic look-alike")
        self.assertTrue(any("Audit Test Twin" in d for _, d in by_id["I3"].rows), "folded duplicate name")
        self.assertTrue(any("no-scheme" in d for _, d in by_id["I8"].rows), "URL without http")
        self.assertTrue(any("Atlantis" in d for _, d in by_id["Q2"].rows), "state not in states table")

    def test_writes_report_and_csvs(self) -> None:
        self._run()
        reports = list(self.out_dir.glob("db_audit_*.md"))
        self.assertEqual(len(reports), 1)
        self.assertIn("## Summary", reports[0].read_text())
        with (self.out_dir / "findings.csv").open() as handle:
            header = next(csv.reader(handle))
        self.assertEqual(header, ["id", "severity", "title", "ref", "detail"])
        with (self.out_dir / "column_profile.csv").open() as handle:
            self.assertIn("institutes", {row["table"] for row in csv.DictReader(handle)})

    def test_shipped_database_has_no_integrity_or_foreign_key_findings(self) -> None:
        findings, _ = audit(DEFAULT_DATABASE, self.out_dir, DOC, LIB)
        by_id = {f.id: f for f in findings}
        self.assertEqual(by_id["I1"].rows, [])
        self.assertEqual(by_id["I2"].rows, [])


if __name__ == "__main__":
    unittest.main()
