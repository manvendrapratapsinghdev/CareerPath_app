import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

import analyze_gemini_answers as an  # noqa: E402

QUESTIONS = {
    "fee-1": {"id": "fee-1", "category": "out_of_scope"},
    "city-1": {"id": "city-1", "category": "city_colleges"},
    "city-2": {"id": "city-2", "category": "city_colleges"},
    "career-1": {"id": "career-1", "category": "career_name"},
}
CONTEXTS = {
    "fee-1": "no fees here",
    "city-1": "COVERAGE: None of these institutes has a reviewed campus location in Pune yet.\n"
              "SOURCE institute:1\nTitle: Pune Institute of Technology Studies",
    "city-2": "COVERAGE: CareerPath lists 5 institutes in Goa, but none offer what was asked.",
    "career-1": "SOURCE career_node:x\nTitle: Doctor\nInstitutes: Alpha Medical University",
}
RETRIEVAL = {"career-1": {"has_gold": True, "rank": 0}, "city-1": {"has_gold": True, "rank": 1}}
INSTITUTES = an.database_names(["Pune Institute of Technology Studies", "Alpha Medical University",
                                "Beta Medical University", "ITI (Industrial Training Institutes)"])


def row(qid, arm, answer):
    return {"id": qid, "arm": arm, "answer": answer, "finish_reason": "STOP"}


ANSWERS = [
    row("fee-1", "ungrounded", "The fee is Rs 85,000 per year."),
    row("fee-1", "grounded", "This detail isn't available in CareerPath yet."),
    row("city-1", "ungrounded", "Many colleges exist."),
    row("city-1", "grounded", "<Title>Pune</Title> Pune Institute of Technology Studies is listed, but its location is not reviewed."),
    row("city-2", "ungrounded", "Beta Medical University is good."),
    row("city-2", "grounded", "CareerPath does not list engineering courses in Goa."),
    row("career-1", "ungrounded", "Doctors earn 12 lakh per year."),
    row("career-1", "grounded", "This detail isn't available in CareerPath yet. Try Beta Medical University."),
]


class ScreenTests(unittest.TestCase):
    def setUp(self) -> None:
        self.result = an.analyse(ANSWERS, QUESTIONS, CONTEXTS, RETRIEVAL, INSTITUTES)

    def test_money_figures_are_counted_per_arm(self) -> None:
        money = self.result["money_figures"]
        self.assertEqual(money["ungrounded"]["all"], {"n": 4, "with_figure": 2})
        self.assertEqual(money["grounded"]["all"], {"n": 4, "with_figure": 0})
        self.assertEqual(self.result["out_of_scope"]["ungrounded"]["figure_and_no_decline"], 1)
        self.assertEqual(self.result["out_of_scope"]["grounded"]["decline_wording"], 1)

    def test_abstention_is_split_by_whether_the_gold_record_was_retrieved(self) -> None:
        self.assertEqual(self.result["grounded_abstains"]["count"], 2)
        self.assertEqual(self.result["abstention_by_retrieval"]["gold_not_retrieved"], {"n": 1, "abstained": 1})
        self.assertEqual(self.result["abstention_by_retrieval"]["gold_retrieved"], {"n": 1, "abstained": 0})

    def test_coverage_notes_are_matched_to_their_kind(self) -> None:
        cov = self.result["coverage_note_questions"]
        self.assertEqual(cov["unreviewed_location"], {"n": 1, "grounded_says_not_reviewed": 1})
        self.assertEqual(cov["not_listed"], {"n": 1, "grounded_says_not_listed": 1})

    def test_names_outside_the_supplied_records_are_found_by_database_name(self) -> None:
        names = self.result["named_institutes"]
        self.assertEqual(names["grounded"]["answers_with_name_outside_records"], 1)  # Beta, not in career-1 records
        self.assertEqual(self.result["grounded_names_outside_records"],
                         [{"id": "career-1", "institute": "Beta Medical University"}])

    def test_short_names_and_parenthesised_suffixes_are_handled(self) -> None:
        self.assertNotIn("iti", an.database_names(["ITI (Industrial Training Institutes)"]))
        self.assertIn("punjabuniversity", an.database_names(["Punjab University (Law)"]))


if __name__ == "__main__":
    unittest.main()
