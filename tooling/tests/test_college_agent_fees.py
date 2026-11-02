"""Tests for the optional fee arrays in the college-agent result."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


TOOLING_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLING_ROOT))

from college_agents.common import (  # noqa: E402
    SCHEMA_PATH,
    PROMPT_PATH,
    load_json,
    normalize_agent_result,
    validate_fees,
)

COURSE_FEE = {
    "course_id": "inst-btech", "academic_year": "2025-26", "fee_type": "tuition",
    "amount_inr": 125000, "per": "year", "category": "all", "seat_type": "",
    "source_url": "https://www.example.edu/fees", "source_kind": "institute", "notes": None,
}
INSTITUTE_FEE = {
    "academic_year": "2025-26", "fee_type": "hostel", "amount_inr": 3000, "per": "month",
    "source_url": "https://www.example.edu/hostel", "source_kind": "institute", "notes": None,
}
DOMAINS = {"example.edu"}
COURSES = {"inst-btech", "inst-mba"}


def _validator(definition: str) -> Draft202012Validator:
    schema = load_json(SCHEMA_PATH)
    return Draft202012Validator({"$ref": f"#/$defs/{definition}", "$defs": schema["$defs"]})


class FeeSchemaTest(unittest.TestCase):
    def test_fees_are_optional_top_level_properties(self) -> None:
        schema = load_json(SCHEMA_PATH)
        self.assertIn("course_fees", schema["properties"])
        self.assertIn("institute_fees", schema["properties"])
        self.assertNotIn("course_fees", schema["required"])
        self.assertNotIn("institute_fees", schema["required"])

    def test_valid_fee_rows_pass(self) -> None:
        self.assertEqual(list(_validator("courseFee").iter_errors(COURSE_FEE)), [])
        self.assertEqual(list(_validator("instituteFee").iter_errors(INSTITUTE_FEE)), [])

    def test_bad_values_are_rejected(self) -> None:
        bad = [
            {**COURSE_FEE, "academic_year": "2025"},
            {**COURSE_FEE, "amount_inr": -5},
            {**COURSE_FEE, "amount_inr": 1500.5},
            {**COURSE_FEE, "fee_type": "donation"},
            {**COURSE_FEE, "category": "unreserved"},
            {**COURSE_FEE, "source_url": "ftp://example.edu/fees"},
            {**COURSE_FEE, "source_kind": "aggregator"},
            {k: v for k, v in COURSE_FEE.items() if k != "source_url"},
        ]
        for row in bad:
            with self.subTest(row=row):
                self.assertTrue(list(_validator("courseFee").iter_errors(row)))
        self.assertTrue(list(_validator("instituteFee").iter_errors({**INSTITUTE_FEE, "per": "year_total"})))

    def test_worker_prompt_tells_agents_the_fee_rules(self) -> None:
        prompt = PROMPT_PATH.read_text()
        for phrase in ("course_fees", "institute_fees", "Never estimate", "academic_year", "aggregator"):
            self.assertIn(phrase, prompt)


class ValidateFeesTest(unittest.TestCase):
    def _errors(self, **fees) -> list[str]:
        return validate_fees(fees, COURSES, DOMAINS)

    def test_clean_fees_have_no_errors(self) -> None:
        self.assertEqual(self._errors(course_fees=[COURSE_FEE], institute_fees=[INSTITUTE_FEE]), [])
        self.assertEqual(self._errors(), [])

    def test_unknown_course_is_reported(self) -> None:
        errors = self._errors(course_fees=[{**COURSE_FEE, "course_id": "inst-ghost"}])
        self.assertEqual(len(errors), 1)
        self.assertIn("unknown course_id", errors[0])

    def test_duplicate_fee_is_reported_but_other_category_is_not(self) -> None:
        self.assertTrue(any("duplicate" in e for e in self._errors(course_fees=[COURSE_FEE, COURSE_FEE])))
        self.assertEqual(self._errors(course_fees=[COURSE_FEE, {**COURSE_FEE, "category": "sc"}]), [])
        self.assertTrue(any("duplicate" in e for e in
                            self._errors(institute_fees=[INSTITUTE_FEE, INSTITUTE_FEE])))

    def test_aggregator_sources_are_rejected_even_for_regulator_kind(self) -> None:
        for host in ("www.shiksha.com", "collegedunia.com", "m.careers360.com", "en.wikipedia.org"):
            fee = {**COURSE_FEE, "source_url": f"https://{host}/x", "source_kind": "regulator"}
            with self.subTest(host=host):
                self.assertTrue(any("aggregator" in e for e in self._errors(course_fees=[fee])))

    def test_institute_fee_must_come_from_an_official_domain(self) -> None:
        offsite = {**COURSE_FEE, "source_url": "https://other-site.org/fees"}
        self.assertTrue(any("outside official domains" in e for e in self._errors(course_fees=[offsite])))
        # A regulator or state committee page may be on another domain.
        regulator = {**offsite, "source_kind": "state_fee_committee"}
        self.assertEqual(self._errors(course_fees=[regulator]), [])
        # A subdomain of the official site is official.
        sub = {**COURSE_FEE, "source_url": "https://admissions.example.edu/fees"}
        self.assertEqual(self._errors(course_fees=[sub]), [])


class NormalizeFeesTest(unittest.TestCase):
    def test_fee_course_ids_get_the_institution_prefix_like_courses(self) -> None:
        result = {
            "courses": [{"course_id": "btech", "career_path_mappings": []}],
            "course_fees": [{"course_id": "btech"}, {"course_id": "inst-mba"}],
        }
        normalize_agent_result(result, "inst")
        self.assertEqual(result["courses"][0]["course_id"], "inst-btech")
        self.assertEqual([f["course_id"] for f in result["course_fees"]], ["inst-btech", "inst-mba"])


if __name__ == "__main__":
    unittest.main()
