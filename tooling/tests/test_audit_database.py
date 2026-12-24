"""Tests for the read-only database audit."""

from __future__ import annotations

import csv
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from audit_database import (  # noqa: E402
    audit, doc_counts, normalise, personal_contact_kind, sha256, variant_key,
)
from fees_ngos_schema import apply as apply_fees_ngos  # noqa: E402
from load_family_batch import DEFAULT_DATABASE  # noqa: E402

CYRILLIC_U = "у"
DOC = REPO_ROOT / "docs/context/VOICE_AGENT_CONTEXT.md"
LIB = REPO_ROOT / "lib"


class HelperTests(unittest.TestCase):
    def test_amount_ranges_are_not_phone_numbers(self) -> None:
        for text in ("Rs 60000-75000 per year", "stipend 70000 80000", "income below 80000-90000"):
            self.assertIsNone(personal_contact_kind(text), text)
        for text in ("call 98765 43210", "+91 98765-43210", "98765-43210", "011-26591234", "a@b.org"):
            self.assertIsNotNone(personal_contact_kind(text), text)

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

    def test_unmapped_courses_are_split_by_whether_a_reason_is_recorded(self) -> None:
        db = sqlite3.connect(self.db_path)
        institute_id = db.execute("select id from institutes order by id limit 1").fetchone()[0]
        for slug, gap in (("audit-no-reason", None), ("audit-blank-reason", "  "),
                          ("audit-with-reason", "No library science node exists.")):
            db.execute(
                "insert into institute_courses (source_id, institute_id, name, level, official_course_url, "
                "verification_status, mapping_gap) values (?, ?, ?, 'UG', 'https://example.edu', 'verified', ?)",
                (slug, institute_id, slug, gap))
        db.commit()
        db.close()
        by_id = {f.id: f for f in self._run()[0]}
        unexplained = " ".join(d for _, d in by_id["T9"].rows)
        explained = " ".join(d for _, d in by_id["T12"].rows)
        self.assertIn("audit-no-reason", unexplained)
        self.assertIn("audit-blank-reason", unexplained, "a blank reason is no reason")
        self.assertNotIn("audit-with-reason", unexplained)
        self.assertIn("audit-with-reason | No library science node exists.", explained)
        self.assertNotIn("audit-no-reason", explained)
        self.assertEqual(by_id["T12"].severity, "info")

    def test_no_state_is_flagged_unless_the_city_is_a_placeholder(self) -> None:
        db = sqlite3.connect(self.db_path)
        db.executemany("insert into institutes (name, city, state) values (?, ?, NULL)", [
            ("Audit Chain Various", "Various"), ("Audit Online Provider", "Online"),
            ("Audit Real Town College", "Jaipur"), ("Audit No City College", None),
        ])
        db.commit()
        db.close()
        by_id = {f.id: f for f in self._run()[0]}
        flagged = " ".join(d for _, d in by_id["C8"].rows)
        self.assertIn("Audit Real Town College", flagged)
        self.assertIn("Audit No City College", flagged)
        self.assertNotIn("Audit Chain Various", flagged)
        self.assertNotIn("Audit Online Provider", flagged)
        placeholders = " ".join(d for _, d in by_id["Q8"].rows)
        self.assertIn("Audit Chain Various", placeholders, "Q8 still lists the placeholder cities")
        self.assertIn("Audit Online Provider", placeholders)

    def test_shipped_database_has_no_integrity_or_foreign_key_findings(self) -> None:
        findings, _ = audit(DEFAULT_DATABASE, self.out_dir, DOC, LIB)
        by_id = {f.id: f for f in findings}
        self.assertEqual(by_id["I1"].rows, [])
        self.assertEqual(by_id["I2"].rows, [])

    def test_shipped_tiers_match_a_rebuild_and_a_difference_is_flagged(self) -> None:
        by_id = {f.id: f for f in audit(DEFAULT_DATABASE, self.out_dir, DOC, LIB)[0]}
        self.assertEqual(by_id["T13"].rows, [])
        db = sqlite3.connect(self.db_path)
        institute, domain, tier = db.execute("select * from institute_domain_tiers limit 1").fetchone()
        db.execute("delete from institute_domain_tiers where institute_id = ? and domain_slug = ?", (institute, domain))
        db.commit()
        db.close()
        by_id = {f.id: f for f in self._run()[0]}
        self.assertEqual(by_id["T13"].rows, [(str(institute), f"{domain} tier {tier}: missing")])

    def test_shipped_database_holds_no_review_tables_or_contact_details(self) -> None:
        by_id = {f.id: f for f in audit(DEFAULT_DATABASE, self.out_dir, DOC, LIB)[0]}
        self.assertEqual(by_id["S1"].rows, [])
        self.assertEqual(by_id["S2"].rows, [])

    def test_review_tables_and_contact_details_are_flagged_without_the_value(self) -> None:
        db = sqlite3.connect(self.db_path)
        db.execute("create table state_institute_extra (id integer)")
        db.execute("insert into institutes (name, source_id) values ('Audit Mob 98765 43210', 'audit-9876543210')")
        db.commit()
        db.close()
        by_id = {f.id: f for f in self._run()[0]}
        self.assertEqual(by_id["S1"].rows, [("state_institute_extra", "0 rows")])
        self.assertEqual([ref.split("#")[0] for ref, _ in by_id["S2"].rows],
                         ["institutes.name", "institutes.source_id"])
        self.assertNotIn("98765", str(by_id["S2"].rows))


class ResearchImporterTests(unittest.TestCase):
    def test_the_importers_refuse_the_shipped_database(self) -> None:
        for script, extra in (("import_india_state_research.py", []),
                              ("import_india_website_cross_check.py", ["results.csv"])):
            for database in ([], ["--database", str(DEFAULT_DATABASE)]):
                run = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / script),
                                      *extra, *database], capture_output=True, text=True)
                self.assertEqual(run.returncode, 2, script)


class FeeNgoAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_path = Path(self.tmp.name) / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        self.out_dir = Path(self.tmp.name) / "audit"

    def _seed(self) -> None:
        db = sqlite3.connect(self.db_path)
        db.execute("PRAGMA foreign_keys = ON")
        apply_fees_ngos(db)
        course = db.execute("select id from institute_courses order by id limit 1").fetchone()[0]
        common = "verified_at, confidence"
        db.execute(
            f"insert into course_fees (course_id, academic_year, fee_type, amount_inr, per, source_url,"
            f" source_kind, {common}) values (?, '2025-26', 'tuition', 0, 'year', 'https://ok.example',"
            f" 'institute', '2026-11-02', 'high')", (course,))
        db.execute(
            f"insert into course_fees (course_id, academic_year, fee_type, amount_inr, per, category,"
            f" source_url, source_kind, {common}) values (?, '2020-21', 'tuition', 6000000, 'year', 'sc',"
            f" 'file:///fees.pdf', 'institute', '2026-11-02', 'low')", (course + 1,))
        db.execute(
            f"insert into ngos (slug, name, kind, description, source_url, {common}) values"
            f" ('audit-ngo', 'Audit NGO', 'mixed', 'Write to help@audit-ngo.example or call 9876543210',"
            f" 'https://ngodarpan.gov.in/', '2026-11-02', 'high')")
        db.execute(
            f"insert into ngo_programmes (ngo_id, name, type, source_url, verified_at)"
            f" select id, 'Orphan programme', 'scholarship', 'https://ok.example', '2026-11-02'"
            f" from ngos where slug = 'audit-ngo'")
        db.commit()
        db.close()

    def test_flags_seeded_fee_and_ngo_defects(self) -> None:
        self._seed()
        findings, unchanged = audit(self.db_path, self.out_dir, DOC, LIB)
        by_id = {f.id: f for f in findings}

        self.assertTrue(unchanged)
        self.assertTrue(any("file:///" in d for _, d in by_id["F1"].rows), "non-http source")
        self.assertEqual([r.split("#")[0] for r, _ in by_id["F2"].rows], ["ngos.description"],
                         "one description holds both an e-mail and a number")
        self.assertEqual(len(by_id["F3"].rows), 1, "zero general tuition")
        self.assertTrue(any("6000000" in d for _, d in by_id["F4"].rows), "implausible tuition")
        self.assertTrue(any("2020-21" in d for _, d in by_id["F5"].rows), "stale fee")
        self.assertTrue(any("Audit NGO" in d for _, d in by_id["F6"].rows), "no registration id or website")
        self.assertEqual(by_id["F7"].rows, [])
        self.assertTrue(any("Orphan programme" in d for _, d in by_id["F8"].rows), "no career node")

    def test_contact_details_are_caught_in_common_formats_and_never_echoed(self) -> None:
        self._seed()
        db = sqlite3.connect(self.db_path)
        for number in ("98765 43210", "+91 98765-43210", "011-26591234"):
            db.execute(
                "insert into ngo_programmes (ngo_id, name, type, eligibility, source_url, verified_at)"
                " select id, ?, 'other', ?, 'https://ok.example', '2026-11-02' from ngos where slug = 'audit-ngo'",
                (f"Call {number}", f"Phone {number} for details"))
        db.commit()
        db.close()

        findings, _ = audit(self.db_path, self.out_dir, DOC, LIB)
        f2 = {f.id: f for f in findings}["F2"]
        refs = [ref.split("#")[0] for ref, _ in f2.rows]
        self.assertEqual(refs.count("ngo_programmes.eligibility"), 3)
        self.assertEqual(refs.count("ngo_programmes.name"), 3)
        # The values must not appear in the findings or in the generated files.
        everything = " ".join(detail for _, detail in f2.rows)
        report = " ".join(p.read_text() for p in self.out_dir.glob("*") if p.suffix in {".md", ".csv"})
        for secret in ("9876543210", "98765 43210", "98765-43210", "26591234", "help@audit-ngo"):
            self.assertNotIn(secret, everything)
            self.assertNotIn(secret, report)

    def test_stale_boundary_year_format_and_url_checks(self) -> None:
        self._seed()
        db = sqlite3.connect(self.db_path)
        course = db.execute("select id from institute_courses order by id limit 1").fetchone()[0]
        ids = [r[0] for r in db.execute("select id from institute_courses where id > ? order by id limit 4", (course + 1,))]
        columns = ("course_id, academic_year, fee_type, amount_inr, per, source_url, source_kind,"
                   " verified_at, confidence")
        for course_id, year in ((ids[0], "2023-24"), (ids[1], "2024-25"), (ids[2], "2025-99")):
            db.execute(f"insert into course_fees ({columns}) values (?, ?, 'tuition', 50000, 'year',"
                       f" 'https://ok.example', 'institute', '2026-11-02', 'high')", (course_id, year))
        db.execute("update ngos set website = 'httpfoo' where slug = 'audit-ngo'")
        db.execute("insert into course_fees (course_id, academic_year, fee_type, amount_inr, per, source_url,"
                   " source_kind, verified_at, confidence) values (?, '2025-26', 'exam', 100,'year',"
                   " 'http:garbage', 'institute', '2026-11-02', 'high')", (ids[3],))
        db.commit()
        db.close()

        findings, _ = audit(self.db_path, self.out_dir, DOC, LIB)
        by_id = {f.id: f for f in findings}
        stale = {ref for ref, _ in by_id["F5"].rows}
        self.assertIn(str(ids[0]), stale, "2023-24 is two years behind 2025-26")
        self.assertNotIn(str(ids[1]), stale, "2024-25 is only one year behind")
        self.assertTrue(any("2025-99" in d for _, d in by_id["F10"].rows))
        sources = [ref for ref, _ in by_id["F1"].rows]
        self.assertTrue(any(r.startswith("ngos.website#") for r in sources), "httpfoo is not a URL")
        self.assertTrue(any(r.startswith("course_fees#") for r in sources), "http:garbage is not a URL")

    def test_partial_schema_is_skipped_not_a_crash(self) -> None:
        db = sqlite3.connect(self.db_path)
        db.execute("create table course_fees (id integer primary key, academic_year text)")
        db.commit()
        db.close()
        findings, _ = audit(self.db_path, self.out_dir, DOC, LIB)
        self.assertFalse([f.id for f in findings if f.id.startswith("F")])

    def test_fee_checks_are_skipped_when_the_tables_do_not_exist(self) -> None:
        findings, _ = audit(self.db_path, self.out_dir, DOC, LIB)
        self.assertFalse([f.id for f in findings if f.id.startswith("F")])


if __name__ == "__main__":
    unittest.main()
