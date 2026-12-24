"""Tests for linking reviewed courses to careers."""

from __future__ import annotations

import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from link_course_careers import DEFAULT_DATABASE, DEFAULT_SOURCE, link  # noqa: E402


class LinkCourseCareersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.courses = json.loads(DEFAULT_SOURCE.read_text(encoding="utf-8"))["courses"]

    def count(self, sql: str) -> int:
        return self.db.execute(sql).fetchone()[0]

    def test_the_shipped_database_has_every_decision(self) -> None:
        self.assertEqual(link(self.db, self.courses), 0)
        self.assertEqual(self.count(
            "SELECT count(*) FROM institute_courses c WHERE coalesce(trim(mapping_gap), '') = '' "
            "AND NOT EXISTS (SELECT 1 FROM course_career_nodes WHERE course_id = c.id)"), 0)
        self.assertEqual(self.count(
            "SELECT count(DISTINCT institute_id) FROM node_institutes "
            "WHERE institute_id IN (1062, 1110, 1112, 1113, 1116)"), 5)

    def test_links_a_course_once_and_keeps_an_earlier_review(self) -> None:
        course = next(c for c in self.courses if "careers" in c)
        row = self.db.execute("SELECT id FROM institute_courses WHERE source_id = ?", (course["course_id"],)).fetchone()
        self.db.execute("DELETE FROM course_career_nodes WHERE course_id = ?", row)
        self.assertEqual(link(self.db, [course]), 1)
        self.assertEqual(link(self.db, [course]), 0)
        self.db.execute("INSERT INTO course_career_nodes VALUES (?, 351, 'x', 'low', 'x')", row)
        with self.assertRaisesRegex(ValueError, "already leads to other careers"):
            link(self.db, [course])

    def test_refuses_an_incomplete_decision_or_another_course(self) -> None:
        course = next(c for c in self.courses if "careers" in c)
        with self.assertRaisesRegex(ValueError, "careers or a reason"):
            link(self.db, [{**course, "careers": []}])
        with self.assertRaisesRegex(ValueError, "not the reviewed course"):
            link(self.db, [{**course, "name": "Another course"}])


if __name__ == "__main__":
    unittest.main()
