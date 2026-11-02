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
        # A subdomain of the official site is official.
        sub = {**COURSE_FEE, "source_url": "https://admissions.example.edu/fees"}
        self.assertEqual(self._errors(course_fees=[sub]), [])
        # A look-alike that merely ends with the domain text is not.
        lookalike = {**COURSE_FEE, "source_url": "https://example.edu.evil.com/fees"}
        self.assertTrue(self._errors(course_fees=[lookalike]))

    def test_institute_fee_without_any_official_domain_is_rejected(self) -> None:
        errors = validate_fees({"course_fees": [COURSE_FEE]}, COURSES, set())
        self.assertTrue(any("needs an official domain" in e for e in errors))

    def test_regulator_and_committee_sources_must_be_government_hosts(self) -> None:
        for host in ("fee.gov.in", "admissions.nic.in", "www.ugc.ac.in", "nmc.org.in", "mcc.nmc.org.in",
                     "aicte-india.org"):
            fee = {**COURSE_FEE, "source_url": f"https://{host}/fees", "source_kind": "state_fee_committee"}
            with self.subTest(host=host):
                self.assertEqual(self._errors(course_fees=[fee]), [])
        for host in ("jagranjosh.com", "notshiksha.com", "collegebatch.com", "gov.in.evil.com"):
            fee = {**COURSE_FEE, "source_url": f"https://{host}/fees", "source_kind": "regulator"}
            with self.subTest(host=host):
                self.assertTrue(any("allowlist" in e or "aggregator" in e
                                    for e in self._errors(course_fees=[fee])))

    def test_url_parser_tricks_are_rejected(self) -> None:
        tricks = [
            "https://shiksha.com./x",                 # trailing-dot host
            "https://shiksha.com\\@example.edu/x",    # backslash + user-info: parsers disagree on the host
            "https://example.edu@shiksha.com/x",      # user-info
            "https://example.edu/x y",                # whitespace
        ]
        for url in tricks:
            for kind in ("institute", "regulator"):
                fee = {**COURSE_FEE, "source_url": url, "source_kind": kind}
                with self.subTest(url=url, kind=kind):
                    self.assertTrue(self._errors(course_fees=[fee]))

    def test_trailing_dot_aggregator_is_named_as_an_aggregator(self) -> None:
        fee = {**COURSE_FEE, "source_url": "https://shiksha.com./x", "source_kind": "regulator"}
        self.assertTrue(any("aggregator" in e for e in self._errors(course_fees=[fee])))

    def test_label_separates_fees_of_one_type_and_term_is_a_valid_unit(self) -> None:
        deposit = {**INSTITUTE_FEE, "fee_type": "other", "per": "one_time"}
        labelled = [{**deposit, "label": "electricity"}, {**deposit, "label": "mess deposit"}]
        self.assertEqual(self._errors(institute_fees=labelled), [])
        self.assertTrue(any("duplicate" in e for e in self._errors(institute_fees=[deposit, deposit])))
        self.assertTrue(any("duplicate" in e for e in self._errors(institute_fees=[labelled[0], labelled[0]])))
        term = {**COURSE_FEE, "per": "term", "label": "tuition (first year)"}
        self.assertEqual(list(_validator("courseFee").iter_errors(term)), [])
        self.assertEqual(list(_validator("instituteFee").iter_errors({**INSTITUTE_FEE, "per": "term"})), [])

    def test_academic_year_must_be_consecutive(self) -> None:
        for year in ("2025-24", "2025-99", "2025-25"):
            with self.subTest(year=year):
                self.assertTrue(any("consecutive" in e for e in
                                    self._errors(course_fees=[{**COURSE_FEE, "academic_year": year}])))
        self.assertEqual(self._errors(course_fees=[{**COURSE_FEE, "academic_year": "1999-00"}]), [])
        self.assertTrue(any("consecutive" in e for e in
                            self._errors(institute_fees=[{**INSTITUTE_FEE, "academic_year": "2025-30"}])))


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
