"""Tests for merging institutes that are in the database twice."""

from __future__ import annotations

import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from audit_database import audit  # noqa: E402
from load_family_batch import DEFAULT_DATABASE, BatchError, near_matches  # noqa: E402
from merge_duplicate_institutes import MERGES, REIMPORTED, apply, main  # noqa: E402

MERGE = MERGES[0]
KEEP, DROP = MERGE.keep_id, MERGE.drop_id
CHILD = 87  # any classified institute; it is made a child of the duplicate
CLONED_COURSES = 4


class MergeDuplicateInstitutesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        self.db = sqlite3.connect(self.db_path)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.addCleanup(self.db.close)
        self._build_duplicate()
        only_merges = mock.patch("merge_duplicate_institutes.REIMPORTED", ())
        only_merges.start()
        self.addCleanup(only_merges.stop)

    def _build_duplicate(self) -> None:
        """Make the state the fix is for: the kept row plus a duplicate, whatever the shipped DB holds."""
        db = self.db
        db.execute("DELETE FROM institutes WHERE id = ?", (DROP,))
        db.execute(
            "INSERT INTO institutes (id, name, city, website, description, source_id, district, state, "
            "institution_type) SELECT ?, ?, city, website, description, 'duplicate-source-id', district, "
            "state, institution_type FROM institutes WHERE id = ?", (DROP, MERGE.drop_name, KEEP))
        db.execute("INSERT INTO campuses (institute_id, name, place_id, is_main) "
                   "SELECT ?, name, place_id, is_main FROM campuses WHERE institute_id = ?", (DROP, KEEP))
        db.execute("INSERT INTO institute_classification (institute_id, group_code, family_slug, ownership, "
                   "statutory_basis, admits_students, is_family_record, regulators, listed, confidence, "
                   "source_url, verified_at, notes) SELECT ?, group_code, family_slug, ownership, "
                   "statutory_basis, admits_students, 0, regulators, listed, confidence, source_url, "
                   "verified_at, 'duplicate' FROM institute_classification WHERE institute_id = ?", (DROP, KEEP))
        db.execute("INSERT INTO institute_categories (institute_id, category) VALUES (?, 'Duplicate only')", (DROP,))
        db.execute("UPDATE institute_classification SET parent_institute_id = ? WHERE institute_id = ?",
                   (DROP, CHILD))
        node = db.execute("SELECT id FROM career_nodes ORDER BY id LIMIT 1").fetchone()[0]
        db.execute("INSERT OR IGNORE INTO node_institutes (node_id, institute_id) VALUES (?, ?)", (node, DROP))
        for index, (course_id, name, level) in enumerate(db.execute(
                "SELECT id, name, level FROM institute_courses WHERE institute_id = ? ORDER BY id LIMIT ?",
                (KEEP, CLONED_COURSES)).fetchall()):
            db.execute("UPDATE institute_courses SET specialization = NULL WHERE id = ?", (course_id,))
            cursor = db.execute(
                "INSERT INTO institute_courses (source_id, institute_id, name, level, specialization, "
                "official_course_url, verification_status) SELECT ?, ?, name, ?, 'Copied specialization', "
                "official_course_url, verification_status FROM institute_courses WHERE id = ?",
                (f"duplicate-course-{index}", DROP, level.lower().replace(" ", "_"), course_id))
            db.execute("INSERT INTO course_career_nodes (course_id, node_id, relation, confidence, mapping_status) "
                       "VALUES (?, ?, 'duplicate', 'low', 'duplicate')", (cursor.lastrowid, node))
        db.commit()

    def _count(self, sql: str, *args: object) -> int:
        return self.db.execute(sql, args).fetchone()[0]

    def test_the_duplicate_is_folded_into_the_kept_row(self) -> None:
        links = self._count("SELECT count(*) FROM course_career_nodes x JOIN institute_courses c "
                            "ON c.id = x.course_id WHERE c.institute_id = ?", KEEP)
        courses = self._count("SELECT count(*) FROM institute_courses WHERE institute_id = ?", KEEP)

        report = apply(self.db, "2026-11-03")
        self.db.commit()

        self.assertEqual((len(report["merged"]), report["already_applied"], report["refused"]), (1, [], []))
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 0)
        self.assertEqual(self._count("SELECT count(*) FROM institute_courses WHERE institute_id = ?", KEEP), courses)
        self.assertEqual(self._count("SELECT count(*) FROM course_career_nodes x JOIN institute_courses c "
                                     "ON c.id = x.course_id WHERE c.institute_id = ?", KEEP), links,
                         "the kept course mappings are not replaced by the duplicate's")
        self.assertEqual(self._count("SELECT count(*) FROM campuses WHERE institute_id = ?", KEEP), 1)
        self.assertEqual(self._count("SELECT count(*) FROM institute_classification WHERE institute_id = ?", KEEP), 1)

    def test_blank_specializations_are_copied_and_nothing_else_of_the_course_changes(self) -> None:
        before = self.db.execute(
            "SELECT id, name, level, credential, mode, duration FROM institute_courses WHERE institute_id = ? "
            "ORDER BY id", (KEEP,)).fetchall()
        apply(self.db, "2026-11-03")
        self.assertEqual(self._count("SELECT count(*) FROM institute_courses WHERE institute_id = ? "
                                     "AND specialization = 'Copied specialization'", KEEP), CLONED_COURSES)
        self.assertEqual(self.db.execute(
            "SELECT id, name, level, credential, mode, duration FROM institute_courses WHERE institute_id = ? "
            "ORDER BY id", (KEEP,)).fetchall(), before)

    def test_a_specialization_the_kept_course_already_has_is_not_overwritten(self) -> None:
        course_id = self.db.execute("SELECT id FROM institute_courses WHERE institute_id = ? ORDER BY id LIMIT 1",
                                    (KEEP,)).fetchone()[0]
        self.db.execute("UPDATE institute_courses SET specialization = 'Own specialization' WHERE id = ?",
                        (course_id,))
        apply(self.db, "2026-11-03")
        self.assertEqual(self._count("SELECT count(*) FROM institute_courses WHERE id = ? "
                                     "AND specialization = 'Own specialization'", course_id), 1)

    def test_categories_and_children_move_to_the_kept_row(self) -> None:
        apply(self.db, "2026-11-03")
        self.assertEqual(self._count("SELECT count(*) FROM institute_categories WHERE institute_id = ? "
                                     "AND category = 'Duplicate only'", KEEP), 1)
        self.assertEqual(self._count("SELECT parent_institute_id FROM institute_classification "
                                     "WHERE institute_id = ?", CHILD), KEEP)

    def test_the_provenance_is_noted_on_the_kept_classification(self) -> None:
        apply(self.db, "2026-11-03")
        notes = self.db.execute("SELECT notes FROM institute_classification WHERE institute_id = ?",
                                (KEEP,)).fetchone()[0]
        self.assertIn(f"duplicate row {DROP}", notes)
        self.assertIn("duplicate-source-id", notes)

    def test_other_institutes_are_untouched(self) -> None:
        others = "SELECT count(*) FROM institute_courses WHERE institute_id NOT IN (?, ?)"
        before = self._count(others, KEEP, DROP)
        institutes = self._count("SELECT count(*) FROM institutes")
        apply(self.db, "2026-11-03")
        self.assertEqual(self._count(others, KEEP, DROP), before)
        self.assertEqual(self._count("SELECT count(*) FROM institutes"), institutes - 1)

    def test_agricultural_family_matches_its_national_count_afterwards(self) -> None:
        def over() -> set[str]:
            findings, _ = audit(self.db_path, self.root / "audit",
                                REPO_ROOT / "docs/context/VOICE_AGENT_CONTEXT.md", REPO_ROOT / "lib")
            return {row[0] for f in findings if f.id == "T4" for row in f.rows}

        self.db.commit()
        self.assertIn("state_agricultural_university", over())
        apply(self.db, "2026-11-03")
        self.db.commit()
        self.assertNotIn("state_agricultural_university", over())

    def test_a_rerun_changes_nothing(self) -> None:
        apply(self.db, "2026-11-03")
        before = self.db.execute("SELECT group_concat(notes) FROM institute_classification").fetchone()
        report = apply(self.db, "2026-11-04")
        self.assertEqual((report["merged"], report["refused"]), ([], []))
        self.assertEqual(len(report["already_applied"]), 1)
        self.assertEqual(self.db.execute("SELECT group_concat(notes) FROM institute_classification").fetchone(),
                         before)

    def test_a_renamed_duplicate_is_refused_and_left_alone(self) -> None:
        self.db.execute("UPDATE institutes SET name = 'Something else' WHERE id = ?", (DROP,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any(str(DROP) in line and "named" in line for line in report["refused"]))
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 1)

    def test_a_renamed_kept_row_is_refused(self) -> None:
        self.db.execute("UPDATE institutes SET name = 'Something else' WHERE id = ?", (KEEP,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("to keep" in line for line in report["refused"]))
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 1)

    def test_rows_at_different_places_are_refused(self) -> None:
        place = self._count("SELECT id FROM places WHERE id NOT IN "
                            "(SELECT place_id FROM campuses WHERE institute_id = ?) LIMIT 1", KEEP)
        self.db.execute("UPDATE campuses SET place_id = ? WHERE institute_id = ?", (place, DROP))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("campus place" in line for line in report["refused"]))
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 1)

    def test_a_duplicate_course_without_a_counterpart_is_refused(self) -> None:
        self.db.execute(
            "INSERT INTO institute_courses (source_id, institute_id, name, level, official_course_url, "
            "verification_status) VALUES ('duplicate-extra', ?, 'A course only the duplicate has', 'diploma', "
            "'https://example.org', 'verified')", (DROP,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("no counterpart" in line and "A course only the duplicate has" in line
                            for line in report["refused"]))
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 1)

    def test_a_table_that_references_institutes_and_is_not_handled_stops_the_run(self) -> None:
        self.db.execute("CREATE TABLE new_links (institute_id INTEGER REFERENCES institutes(id))")
        with self.assertRaises(BatchError):
            apply(self.db, "2026-11-03")
        self.assertEqual(self._count("SELECT count(*) FROM institutes WHERE id = ?", DROP), 1)

    def test_cli_dry_run_writes_nothing_and_write_commits(self) -> None:
        self.db.close()

        def duplicates() -> int:
            connection = sqlite3.connect(self.db_path)
            try:
                return connection.execute("SELECT count(*) FROM institutes WHERE id = ?", (DROP,)).fetchone()[0]
            finally:
                connection.close()

        self.assertEqual(duplicates(), 1)
        self.assertEqual(main(["--database", str(self.db_path)]), 0)
        self.assertEqual(duplicates(), 1)
        self.assertEqual(main(["--database", str(self.db_path), "--write"]), 0)
        self.assertEqual(duplicates(), 0)
        self.db = sqlite3.connect(self.db_path)  # reopened so addCleanup closes a live handle


class ReimportedInstitutesTest(unittest.TestCase):
    """Puts each re-imported duplicate back into a copy of the shipped database, then merges it."""

    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.db.execute("PRAGMA foreign_keys = ON")
        self.node = self.db.execute("SELECT min(id) FROM career_nodes").fetchone()[0]
        for merge in REIMPORTED:
            self.db.execute("DELETE FROM institutes WHERE id = ?", (merge.drop_id,))
            self.db.execute("UPDATE institutes SET source_id = NULL, district = NULL WHERE id = ?", (merge.keep_id,))
            self.db.execute(
                "INSERT INTO institutes (id, name, city, state, website, district, source_id) "
                "SELECT ?, ?, city, state, 'https://new.example/', 'New district', ? FROM institutes WHERE id = ?",
                (merge.drop_id, merge.drop_name, f"research-{merge.drop_id}", merge.keep_id))
            self.db.execute("INSERT INTO node_institutes VALUES (?, ?)", (self.node, merge.drop_id))
            course = self.db.execute(
                "INSERT INTO institute_courses (source_id, institute_id, name, level, official_course_url, "
                "verification_status) VALUES (?, ?, 'Only on the new row', 'UG', 'https://e.org', 'verified')",
                (f"new-course-{merge.drop_id}", merge.drop_id)).lastrowid
            self.db.execute("INSERT INTO course_career_nodes (course_id, node_id, relation, confidence, "
                            "mapping_status) VALUES (?, ?, 'x', 'high', 'x')", (course, self.node))

    def test_the_older_row_gets_everything_and_the_source_id(self) -> None:
        courses = self.db.execute("SELECT count(*) FROM institute_courses").fetchone()
        report = apply(self.db, "2026-12-24")
        self.assertEqual((len(report["merged"]), report["refused"]), (len(REIMPORTED), []))
        self.assertEqual(self.db.execute("SELECT count(*) FROM institute_courses").fetchone(), courses)
        for merge in REIMPORTED:
            self.assertIsNone(self.db.execute("SELECT 1 FROM institutes WHERE id = ?", (merge.drop_id,)).fetchone())
            self.assertEqual(
                self.db.execute("SELECT name, source_id, website, district FROM institutes WHERE id = ?",
                                (merge.keep_id,)).fetchone(),
                (merge.keep_name, f"research-{merge.drop_id}", "https://new.example/", "New district"))
            self.assertIsNotNone(self.db.execute(
                "SELECT 1 FROM institute_courses c JOIN course_career_nodes x ON x.course_id = c.id "
                "JOIN node_institutes n ON n.institute_id = c.institute_id AND n.node_id = x.node_id "
                "WHERE c.source_id = ? AND c.institute_id = ?",
                (f"new-course-{merge.drop_id}", merge.keep_id)).fetchone())
        self.assertEqual(apply(self.db, "2026-12-24")["merged"], [])

    def test_the_importer_would_warn_about_each_pair(self) -> None:
        for merge in REIMPORTED:
            self.assertIn(merge.keep_id, near_matches(self.db, merge.drop_id), merge.drop_name)

    def test_same_name_in_another_city_is_no_match(self) -> None:
        merge = REIMPORTED[0]
        self.db.execute("UPDATE institutes SET city = 'Noida' WHERE id = ?", (merge.drop_id,))
        self.assertNotIn(merge.keep_id, near_matches(self.db, merge.drop_id))

    def test_imported_names_are_cleaned(self) -> None:
        self.db.execute("UPDATE institutes SET name = 'Old', source_id = 'old' WHERE id = 685")
        self.assertIn("685", apply(self.db, "2026-12-24")["cleaned"])
        self.assertEqual(self.db.execute("SELECT name, source_id FROM institutes WHERE id = 685").fetchone(),
                         ("C.C.R.D. College, Muzaffarnagar", "c-c-r-d-college-muzaffarnagar"))
        self.assertEqual(apply(self.db, "2026-12-24")["cleaned"], [])

    def test_course_source_ids_lose_the_phone_number(self) -> None:
        self.db.execute(
            "INSERT INTO institute_courses (source_id, institute_id, name, level, official_course_url, "
            "verification_status) VALUES ('c-c-r-d-college-muzaffarnagar-mob-no-0000000000-0131-0000000-ccrd-test', "
            "685, 'Test', 'UG', 'https://e.org', 'verified')")
        self.assertEqual(apply(self.db, "2026-12-24")["cleaned_course_ids"], ["1"])
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM institute_courses WHERE source_id = 'c-c-r-d-college-muzaffarnagar-ccrd-test'").fetchone())
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM institute_courses WHERE source_id LIKE '%-mob-no-%'").fetchone(), (0,))


if __name__ == "__main__":
    unittest.main()
