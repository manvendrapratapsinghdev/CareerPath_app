"""Tests for refreshing the evaluation answers without changing the questions."""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_eval_set import DEFAULT_DATABASE  # noqa: E402
from refresh_eval_gold import refresh  # noqa: E402

NO_BTECH = {"id": "n", "category": "no_coverage", "query": "B.Tech institutes in Jharkhand",
            "gold": {"within": []}, "expect": {"should_say_no_coverage": True}, "notes": "none"}


class RefreshEvalGoldTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.db.row_factory = sqlite3.Row

    def test_a_question_gets_answers_once_a_course_is_there(self) -> None:
        self.db.execute("DELETE FROM institute_courses")
        self.assertEqual(refresh(self.db, [NO_BTECH]), [NO_BTECH])
        institute = self.db.execute("SELECT id FROM institutes WHERE state = 'Jharkhand' ORDER BY id").fetchone()[0]
        self.db.execute("INSERT INTO institute_courses (source_id, institute_id, name, level, "
                        "official_course_url, verification_status) "
                        "VALUES ('x', ?, 'B.Tech. in Civil Engineering', 'UG', 'https://x', 'verified')", (institute,))
        answered = refresh(self.db, [NO_BTECH])[0]
        self.assertEqual((answered["query"], answered["category"]), (NO_BTECH["query"], "course_in_place"))
        self.assertEqual(answered["gold"]["any"], [f"institute:{institute}"])
        self.assertIn(institute, answered["gold"]["within"])
        self.assertNotIn("expect", answered)

    def test_a_city_includes_the_district_named_after_it(self) -> None:
        old = {"id": "c", "category": "city_colleges", "query": "colleges in Nashik", "gold": {"within": [1078]}}
        self.assertEqual(refresh(self.db, [old])[0]["gold"]["within"], [1078, 1079])

    def test_other_questions_stay_and_a_missing_answer_is_an_error(self) -> None:
        other = {"id": "o", "category": "ranking", "query": "rank?", "gold": {"any": ["institute:12"]}}
        self.assertEqual(refresh(self.db, [other]), [other])
        with self.assertRaisesRegex(ValueError, "no longer in the database"):
            refresh(self.db, [{**other, "gold": {"any": ["institute:999999"]}}])


if __name__ == "__main__":
    unittest.main()
