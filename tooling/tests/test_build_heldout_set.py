import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from build_eval_set import DEFAULT_DATABASE, connect_readonly, validate  # noqa: E402
from build_heldout_set import SEED, build, used_text  # noqa: E402

DEV = REPO_ROOT / "research/eval/questions.json"


class HeldOutSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dev = json.loads(DEV.read_text(encoding="utf-8"))
        con = connect_readonly(DEFAULT_DATABASE)
        try:
            cls.questions = build(con, cls.dev)
            cls.again = build(con, cls.dev)
        finally:
            con.close()

    def test_is_sound_and_deterministic(self) -> None:
        self.assertEqual(validate(self.questions), [])
        self.assertEqual(self.questions, self.again)
        self.assertGreaterEqual(len(self.questions), 150)

    def test_never_reuses_a_development_query(self) -> None:
        dev_queries = {q["query"].lower() for q in self.dev["questions"]}
        reused = [q["query"] for q in self.questions if q["query"].lower() in dev_queries]
        self.assertEqual(reused, [])

    def test_place_subjects_are_disjoint_from_development(self) -> None:
        seen = used_text(self.dev)
        con = connect_readonly(DEFAULT_DATABASE)
        try:
            for q in self.questions:
                if q["category"] not in ("city_colleges", "state_colleges", "course_in_place"):
                    continue
                ids = [int(i) for i in q["gold"]["within"]]
                if not ids:
                    continue
                marks = ",".join("?" * len(ids))
                places = {str(r[0]).lower() for r in con.execute(
                    f"SELECT city FROM institutes WHERE id IN ({marks}) "
                    f"UNION SELECT state FROM institutes WHERE id IN ({marks})", ids + ids) if r[0]}
                for place in (p for p in places if p in q["query"].lower()):
                    self.assertNotIn(place, seen, f"{q['id']}: {place} was in a development question")
        finally:
            con.close()

    def test_seed_differs_from_development(self) -> None:
        self.assertNotEqual(SEED, self.dev["meta"]["seed"])


if __name__ == "__main__":
    unittest.main()
