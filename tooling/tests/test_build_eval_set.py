import json
import random
import sqlite3
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tooling import build_eval_set as ev  # noqa: E402
from tooling import summarize_eval as summary  # noqa: E402

DATABASE = REPO_ROOT / "assets/data/career_path.db"


class PerturbTests(unittest.TestCase):
    def test_changes_the_word_and_keeps_it_close(self):
        rng = random.Random(1)
        for word in ["pharmacist", "engineering", "journalist", "architect"]:
            broken = ev.perturb(word, rng)
            self.assertNotEqual(broken, word)
            self.assertLessEqual(abs(len(broken) - len(word)), 1)
            self.assertEqual(broken[0], word[0])

    def test_is_deterministic_for_a_seed(self):
        self.assertEqual(ev.perturb("pharmacist", random.Random(7)),
                         ev.perturb("pharmacist", random.Random(7)))


class ValidateTests(unittest.TestCase):
    def test_accepts_a_sound_question(self):
        good = [{"id": "a-1", "query": "q", "gold": {"any": ["institute:1"]}}]
        self.assertEqual(ev.validate(good), [])

    def test_flags_duplicates_empty_queries_and_missing_gold(self):
        bad = [
            {"id": "a-1", "query": "q", "gold": {"any": ["x"]}},
            {"id": "a-1", "query": " ", "gold": {"any": ["x"]}},
            {"id": "a-2", "query": "q"},
            {"id": "a-3", "query": "q", "gold": {"any": []}},
        ]
        problems = " ".join(ev.validate(bad))
        for text in ("duplicate id", "empty query", "no gold and no expectation", "gold.any is empty"):
            self.assertIn(text, problems)


@unittest.skipUnless(DATABASE.exists(), "bundled database not present")
class BundledDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        con = ev.connect_readonly(DATABASE)
        cls.first = ev.build(con)
        cls.second = ev.build(con)
        cls.slugs = {r["slug"] for r in con.execute("SELECT slug FROM career_nodes")}
        cls.institutes = {r["id"] for r in con.execute("SELECT id FROM institutes")}
        cls.books = {r["id"] for r in con.execute("SELECT id FROM books")}
        con.close()

    def test_same_seed_gives_the_same_set(self):
        self.assertEqual(self.first, self.second)

    def test_set_is_valid_and_covers_every_category(self):
        self.assertEqual(ev.validate(self.first), [])
        categories = {q["category"] for q in self.first}
        for name in ev.COUNTS:
            self.assertIn(name, categories)
        self.assertIn("hand_curated", categories)
        self.assertIn("guardrail", categories)

    def test_every_gold_id_exists_in_the_database(self):
        for q in self.first:
            for source in q.get("gold", {}).get("any", []):
                kind, _, key = source.partition(":")
                if kind == "career_node":
                    self.assertIn(key, self.slugs, q["id"])
                elif kind == "institute":
                    self.assertIn(int(key), self.institutes, q["id"])
                elif kind == "book":
                    self.assertIn(int(key), self.books, q["id"])
                else:
                    self.fail(f"{q['id']}: unknown source kind {kind}")

    def test_no_coverage_questions_allow_no_institute(self):
        rows = [q for q in self.first if q["category"] == "no_coverage"]
        self.assertTrue(rows)
        for q in rows:
            self.assertEqual(q["gold"]["within"], [])

    def test_building_does_not_modify_the_database(self):
        before = ev.sha256(DATABASE)
        con = ev.connect_readonly(DATABASE)
        ev.build(con)
        con.close()
        self.assertEqual(ev.sha256(DATABASE), before)

    def test_readonly_connection_refuses_writes(self):
        con = ev.connect_readonly(DATABASE)
        with self.assertRaises(sqlite3.OperationalError):
            con.execute("CREATE TABLE scratch (x INTEGER)")
        con.close()


class CityGoldTests(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute("CREATE TABLE institutes (id INTEGER, city TEXT, state TEXT)")
        self.con.executemany("INSERT INTO institutes VALUES (?, ?, ?)", [
            (1, "Indore", "Madhya Pradesh"), (2, "INDORE", "Madhya Pradesh"),
            (3, "Bangalore", "Karnataka"), (4, "Bengaluru", "Karnataka"),
            (5, "Indore", "Other State"), (6, "Bhopal", "Madhya Pradesh"),
        ])

    def test_counts_every_casing_of_the_city(self):
        self.assertEqual(sorted(ev.city_ids(self.con, "INDORE", "Madhya Pradesh")), [1, 2])

    def test_counts_known_alias_spellings(self):
        self.assertEqual(sorted(ev.city_ids(self.con, "Bengaluru", "Karnataka")), [3, 4])

    def test_stays_inside_the_state(self):
        self.assertNotIn(5, ev.city_ids(self.con, "Indore", "Madhya Pradesh"))


class SummariseTests(unittest.TestCase):
    def _block(self):
        return {"questions": 2, "gold_questions": 2, "hit_at_1": "0.500", "hit_at_3": "0.500",
                "hit_any": "1.000", "mrr": "0.750"}

    def test_renders_tables_and_failure_reasons(self):
        variants = {v: {"overall": self._block(),
                        "by_category": {"institute_name": self._block()},
                        "by_style": {"plain": self._block()}}
                    for v in ("full", "plain")}
        records = [
            {"variant": "full", "category": "institute_name", "has_gold": True, "rank": 1,
             "coverage_note": False, "empty": False},
            {"variant": "full", "category": "institute_name", "has_gold": True, "rank": 0,
             "coverage_note": True, "empty": False},
        ]
        report = {"meta": {"question_set": {"total": 2, "as_of": "2026-11-02",
                                              "database_sha256": "a" * 64}},
                  "summary": variants, "records": records,
                  "guardrails": [{"correct": False, "query": "q", "note": "n",
                                  "want": {"abusive": True}, "got": {"abusive": False}}]}
        text = summary.render(json.loads(json.dumps(report)))
        self.assertIn("# Retrieval ablation results", text)
        self.assertIn("miss: 'no institutes there' note", text)
        self.assertIn("0 of 1 labelled cases", text)

    def test_failure_breakdown_separates_causes(self):
        def rec(variant, rank, note=False, empty=False):
            return {"variant": variant, "category": "c", "has_gold": True, "rank": rank,
                    "coverage_note": note, "empty": empty}

        records = [rec("full", 2), rec("full", 0, note=True), rec("full", 0, empty=True),
                   rec("full", 0), rec("plain", 1)]
        counts = summary.failure_breakdown(records, "full")["c"]
        self.assertEqual(counts["hit"], 1)
        self.assertEqual(counts["miss: 'no institutes there' note"], 1)
        self.assertEqual(counts["miss: empty result"], 1)
        self.assertEqual(counts["miss: other records returned"], 1)


if __name__ == "__main__":
    unittest.main()
