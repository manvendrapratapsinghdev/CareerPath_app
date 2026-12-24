"""Tests for adding the reviewed research courses."""

from __future__ import annotations

import copy
import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from import_reviewed_courses import DEFAULT_DATABASE, DEFAULT_SOURCE, add_courses  # noqa: E402


class ReviewedCoursesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.courses = json.loads(DEFAULT_SOURCE.read_text(encoding="utf-8"))["courses"]

    def stored(self) -> dict[str, str]:
        return dict(self.db.execute("SELECT source_id, verification_status FROM institute_courses"))

    def test_the_shipped_database_has_only_the_approved_courses_marked_partial(self) -> None:
        self.assertEqual(add_courses(self.db, self.courses), 0)
        stored = self.stored()
        for course in self.courses:
            if course["review"] == "approved":
                self.assertTrue(stored[course["course_id"]].endswith("_partial_list"))
            else:
                self.assertNotIn(course["course_id"], stored)

    def test_adds_a_missing_course_with_its_career_once(self) -> None:
        course = next(c for c in self.courses if c["review"] == "approved" and c["career_nodes"])
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("DELETE FROM institute_courses WHERE source_id = ?", (course["course_id"],))
        self.assertEqual(add_courses(self.db, self.courses), 1)
        self.assertEqual(add_courses(self.db, self.courses), 0)
        nodes = {row[0] for row in self.db.execute(
            "SELECT node_id FROM course_career_nodes WHERE course_id = "
            "(SELECT id FROM institute_courses WHERE source_id = ?)", (course["course_id"],))}
        self.assertEqual(nodes, {node["node_id"] for node in course["career_nodes"]})

    def test_applies_a_correction_to_a_course_added_earlier(self) -> None:
        course = next(c for c in self.courses if c["review"] == "approved" and c["career_nodes"])
        row = self.db.execute("SELECT id FROM institute_courses WHERE source_id = ?", (course["course_id"],)).fetchone()
        self.db.execute("UPDATE institute_courses SET level = 'wrong' WHERE id = ?", row)
        self.db.execute("UPDATE course_career_nodes SET node_id = 351 WHERE course_id = ?", row)
        self.assertEqual(add_courses(self.db, [c for c in self.courses if c["institute_id"] == course["institute_id"]]), 0)
        self.assertEqual(self.db.execute("SELECT level FROM institute_courses WHERE id = ?", row).fetchone()[0], course["level"])
        self.assertEqual({node for (node,) in self.db.execute(
            "SELECT node_id FROM course_career_nodes WHERE course_id = ?", row)},
            {node["node_id"] for node in course["career_nodes"]})

    def test_refuses_a_wrong_institute_or_one_with_other_courses(self) -> None:
        course = copy.deepcopy(next(c for c in self.courses if c["review"] == "approved"))
        with self.assertRaisesRegex(ValueError, "is not"):
            add_courses(self.db, [{**course, "institute_name": "Another college"}])
        with self.assertRaisesRegex(ValueError, "already has other courses"):
            add_courses(self.db, [course])


if __name__ == "__main__":
    unittest.main()
