"""Tests for the T4 family over-count fixes."""

from __future__ import annotations

import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from audit_database import audit  # noqa: E402
from fix_family_overcounts import FIXES, Attach, apply, main  # noqa: E402
from load_family_batch import DEFAULT_DATABASE  # noqa: E402

DELHI_SCHOOL_OF_ECONOMICS = 87
UNIVERSITY_OF_DELHI = 51
GGSIPU_LAW_SCHOOL = 393


class FixFamilyOvercountsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        self.db = sqlite3.connect(self.db_path)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.addCleanup(self.db.close)
        # The shipped DB may already carry the fixes; start every test from the state they fix.
        for fix in FIXES:
            if isinstance(fix, Attach):
                self.db.execute("UPDATE institute_classification SET parent_institute_id = NULL "
                                "WHERE institute_id = ?", (fix.child_id,))
            else:
                self.db.execute("UPDATE institute_classification SET family_slug = 'state_law_university' "
                                "WHERE institute_id = ?", (fix.institute_id,))
        self.db.commit()

    def _t4_families(self) -> set[str]:
        findings, _ = audit(self.db_path, self.root / "audit",
                            REPO_ROOT / "docs/context/VOICE_AGENT_CONTEXT.md", REPO_ROOT / "lib")
        return {row[0] for f in findings if f.id == "T4" for row in f.rows}

    def test_every_fix_names_a_row_that_exists(self) -> None:
        for fix in FIXES:
            institute_id = fix.child_id if isinstance(fix, Attach) else fix.institute_id
            name = fix.child_name if isinstance(fix, Attach) else fix.name
            with self.subTest(institute_id):
                self.assertEqual(
                    self.db.execute("SELECT name FROM institutes WHERE id = ?", (institute_id,)).fetchone(),
                    (name,))

    def test_apply_attaches_children_and_moves_the_law_school(self) -> None:
        apply(self.db, "2026-11-03")
        self.db.commit()
        parent = lambda i: self.db.execute(  # noqa: E731
            "SELECT parent_institute_id FROM institute_classification WHERE institute_id = ?", (i,)).fetchone()[0]
        self.assertEqual(parent(DELHI_SCHOOL_OF_ECONOMICS), UNIVERSITY_OF_DELHI)
        self.assertEqual(
            self.db.execute("SELECT family_slug, group_code FROM institute_classification WHERE institute_id = ?",
                            (GGSIPU_LAW_SCHOOL,)).fetchone(),
            ("state_university", "G4"))
        notes = self.db.execute("SELECT notes FROM institute_classification WHERE institute_id = ?",
                                (DELHI_SCHOOL_OF_ECONOMICS,)).fetchone()[0]
        self.assertIn("Department of Economics", notes, "the original evidence note is kept")
        self.assertIn("fix_family_overcounts.py", notes)

    def test_central_and_law_families_match_their_national_count_afterwards(self) -> None:
        apply(self.db, "2026-11-03")
        self.db.commit()
        over = self._t4_families()
        self.assertNotIn("central_university", over)
        self.assertNotIn("state_law_university", over)

    def test_only_classification_rows_change_and_the_tier_table_is_left_alone(self) -> None:
        tiers = "SELECT institute_id, domain_slug, tier FROM institute_domain_tiers ORDER BY 1, 2"
        before_tiers = self.db.execute(tiers).fetchall()
        before = {t: self.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                  for t in ("institutes", "institute_courses", "course_career_nodes", "institute_classification")}
        apply(self.db, "2026-11-03")
        self.assertEqual(self.db.execute(tiers).fetchall(), before_tiers)
        self.assertEqual({t: self.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in before}, before)

    def test_a_rerun_changes_nothing(self) -> None:
        apply(self.db, "2026-11-03")
        before = self.db.execute("SELECT group_concat(notes) FROM institute_classification").fetchone()
        report = apply(self.db, "2026-11-04")
        self.assertEqual((report["attached"], report["moved"], report["refused"]), ([], [], []))
        self.assertEqual(len(report["already_applied"]), len(FIXES))
        self.assertEqual(self.db.execute("SELECT group_concat(notes) FROM institute_classification").fetchone(),
                         before)

    def test_a_row_whose_name_changed_is_refused_not_touched(self) -> None:
        self.db.execute("UPDATE institutes SET name = 'Something else' WHERE id = ?", (DELHI_SCHOOL_OF_ECONOMICS,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("87" in line for line in report["refused"]))
        self.assertIsNone(self.db.execute(
            "SELECT parent_institute_id FROM institute_classification WHERE institute_id = ?",
            (DELHI_SCHOOL_OF_ECONOMICS,)).fetchone()[0])

    def test_a_family_in_another_group_is_refused(self) -> None:
        self.db.execute("UPDATE institute_classification SET group_code = 'G3' WHERE institute_id = ?",
                        (GGSIPU_LAW_SCHOOL,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("393" in line and "group" in line for line in report["refused"]))
        self.assertEqual(self.db.execute(
            "SELECT family_slug FROM institute_classification WHERE institute_id = ?",
            (GGSIPU_LAW_SCHOOL,)).fetchone()[0], "state_law_university")

    def test_a_row_that_is_a_child_of_someone_else_is_refused(self) -> None:
        self.db.execute("UPDATE institute_classification SET parent_institute_id = 239 WHERE institute_id = ?",
                        (DELHI_SCHOOL_OF_ECONOMICS,))
        report = apply(self.db, "2026-11-03")
        self.assertTrue(any("87" in line and "another institute" in line for line in report["refused"]))

    def test_cli_dry_run_writes_nothing_and_write_commits(self) -> None:
        def fingerprint() -> tuple:
            connection = sqlite3.connect(self.db_path)
            try:
                return connection.execute(
                    "SELECT count(parent_institute_id), group_concat(family_slug) FROM institute_classification"
                ).fetchone()
            finally:
                connection.close()

        before = fingerprint()
        self.db.close()
        self.assertEqual(main(["--database", str(self.db_path)]), 0)
        self.assertEqual(fingerprint(), before)
        self.assertEqual(main(["--database", str(self.db_path), "--write"]), 0)
        self.assertNotEqual(fingerprint(), before)
        self.db = sqlite3.connect(self.db_path)  # reopened so addCleanup closes a live handle


if __name__ == "__main__":
    unittest.main()
