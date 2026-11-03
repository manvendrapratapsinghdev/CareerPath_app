#!/usr/bin/env python3
"""Validate and load official fee results into course_fees / institute_fees.

Input is one JSON per institute (research/fee_pilot/<institute_id>.json):

  {"institute_id": 587, "institute_name": "...", "official_domains": ["example.edu"],
   "course_fees":    [{"course_id": "<institute_courses.id>", "academic_year": "2025-26", "fee_type": "tuition",
                       "amount_inr": 100000, "per": "year", "category": "all", "seat_type": "",
                       "source_url": "https://...", "source_kind": "institute", "notes": null,
                       "evidence": "short snippet copied from the source", "confidence": "high"}],
   "institute_fees": [{... same without course_id ...}],
   "agent_notes": ["..."]}

Every fee is checked with the college-agent rules (schema shape, a course of this institute, no duplicates,
official or government source, no aggregators, consecutive academic year) and must carry non-empty evidence.
`confidence` is optional (default --confidence, "medium"): independent verification upgrades or downgrades it.

Nothing is written unless every file is valid AND --write is given (dry run by default, on a scratch copy of the
database, so the target is never touched; --write is one transaction). The fee
tables are created in the target database if missing. Re-loading a fee replaces the earlier row.

Usage:
  python3 tooling/load_fee_batch.py research/fee_pilot/*.json --database /tmp/career_path_copy.db [--write]
         [--confidence medium] [--min-confidence high] [--sheet research/fee_pilot/verification_sheet.csv]
--min-confidence skips fees below that level (the queries in the app do not filter by confidence, so what is
loaded into a shipped database must already be verified).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from college_agents.common import SCHEMA_PATH, load_json, normalized_hostname, validate_fees  # noqa: E402
from fees_ngos_schema import apply as apply_fees_ngos  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"
CONFIDENCES = ("low", "medium", "high")  # ascending, so the index is the rank
EXTRA_KEYS = ("evidence", "confidence")  # allowed in the pilot file, not part of the agent-result schema


class BatchError(Exception):
    """A file failed validation; nothing is written."""


def _shape_validator(definition: str) -> Draft202012Validator:
    schema = load_json(SCHEMA_PATH)
    return Draft202012Validator({"$ref": f"#/$defs/{definition}", "$defs": schema["$defs"]})


def _split_extras(fee: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    return ({k: v for k, v in fee.items() if k not in EXTRA_KEYS},
            {k: fee[k] for k in EXTRA_KEYS if k in fee})


def validate_file(db: sqlite3.Connection, payload: dict[str, Any]) -> list[str]:
    """Every problem with one institute's result; empty when it is loadable."""
    errors: list[str] = []
    institute = db.execute("select id, name, website from institutes where id = ?",
                           (payload.get("institute_id"),)).fetchone()
    if institute is None:
        return [f"unknown institute_id {payload.get('institute_id')!r}"]
    course_ids = {str(row[0]) for row in db.execute(
        "select id from institute_courses where institute_id = ?", (institute[0],))}

    domains = {d.casefold().removeprefix("www.") for d in payload.get("official_domains", []) if d}
    if institute[2]:
        domains.add(normalized_hostname(institute[2]))

    cleaned: dict[str, list[dict[str, Any]]] = {"course_fees": [], "institute_fees": []}
    for key, definition in (("course_fees", "courseFee"), ("institute_fees", "instituteFee")):
        validator = _shape_validator(definition)
        for index, fee in enumerate(payload.get(key, [])):
            core, extras = _split_extras(fee)
            label = f"{key}[{index}]"
            errors += [f"{label}: {e.message}" for e in validator.iter_errors(core)]
            if not str(extras.get("evidence", "")).strip():
                errors.append(f"{label}: evidence (a snippet copied from the source) is required")
            if extras.get("confidence", "medium") not in CONFIDENCES:
                errors.append(f"{label}: confidence must be one of {CONFIDENCES}")
            cleaned[key].append(core)
    if not errors:  # validate_fees assumes schema-valid rows
        errors += validate_fees(cleaned, course_ids, domains)
    return errors


def load_file(db: sqlite3.Connection, payload: dict[str, Any], default_confidence: str,
              today: str, min_confidence: str = "low") -> dict[str, int]:
    counts = {"course_fees": 0, "institute_fees": 0, "skipped_below_floor": 0}
    floor = CONFIDENCES.index(min_confidence)

    def below_floor(fee: dict[str, Any]) -> bool:
        skip = CONFIDENCES.index(fee.get("confidence", default_confidence)) < floor
        counts["skipped_below_floor"] += skip
        return skip

    for fee in payload.get("course_fees", []):
        if below_floor(fee):
            continue
        db.execute(
            "INSERT INTO course_fees (course_id, academic_year, fee_type, amount_inr, per, category, seat_type,"
            " label, source_url, source_kind, verified_at, confidence, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(course_id, academic_year, fee_type, category, seat_type, label) DO UPDATE SET"
            " amount_inr=excluded.amount_inr, per=excluded.per, source_url=excluded.source_url,"
            " source_kind=excluded.source_kind, verified_at=excluded.verified_at,"
            " confidence=excluded.confidence, notes=excluded.notes",
            (int(fee["course_id"]), fee["academic_year"], fee["fee_type"], fee["amount_inr"], fee["per"],
             fee["category"], fee["seat_type"], fee.get("label", ""), fee["source_url"], fee["source_kind"], today,
             fee.get("confidence", default_confidence), fee["notes"]))
        counts["course_fees"] += 1
    for fee in payload.get("institute_fees", []):
        if below_floor(fee):
            continue
        db.execute(
            "INSERT INTO institute_fees (institute_id, academic_year, fee_type, amount_inr, per, label, source_url,"
            " source_kind, verified_at, confidence, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(institute_id, academic_year, fee_type, label) DO UPDATE SET amount_inr=excluded.amount_inr,"
            " per=excluded.per, source_url=excluded.source_url, source_kind=excluded.source_kind,"
            " verified_at=excluded.verified_at, confidence=excluded.confidence, notes=excluded.notes",
            (payload["institute_id"], fee["academic_year"], fee["fee_type"], fee["amount_inr"], fee["per"],
             fee.get("label", ""), fee["source_url"], fee["source_kind"], today, fee.get("confidence", default_confidence),
             fee["notes"]))
        counts["institute_fees"] += 1
    return counts


SHEET_COLUMNS = ("institute_id", "institute_name", "kind", "course_id", "course_name", "academic_year",
                 "fee_type", "label", "amount_inr", "per", "category", "seat_type", "source_url", "evidence")


def verification_rows(db: sqlite3.Connection, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per fee for the independent re-check against the live source page."""
    rows = []
    for kind, key in (("course", "course_fees"), ("institute", "institute_fees")):
        for fee in payload.get(key, []):
            name = ""
            if kind == "course":
                found = db.execute("select name from institute_courses where id = ?",
                                   (int(fee["course_id"]),)).fetchone()
                name = found[0] if found else ""
            rows.append({"institute_id": payload["institute_id"], "institute_name": payload.get("institute_name", ""),
                         "kind": kind, "course_id": fee.get("course_id", ""), "course_name": name,
                         **{c: fee.get(c, "") for c in ("academic_year", "fee_type", "label", "amount_inr", "per",
                                                         "category", "seat_type", "source_url", "evidence")}})
    return rows


def load_batch(paths: list[Path], database: Path, write: bool, default_confidence: str = "medium",
               sheet: Path | None = None, min_confidence: str = "low") -> dict[str, Any]:
    # A dry run works on a throw-away copy: schema creation (executescript) commits on its own,
    # so a rollback alone would still leave the new tables in the target database.
    scratch = None if write else tempfile.TemporaryDirectory()
    target = database
    if scratch is not None:
        target = Path(scratch.name) / database.name
        shutil.copyfile(database, target)
    db = sqlite3.connect(target)
    db.execute("PRAGMA foreign_keys = ON")
    try:
        payloads = {path: json.loads(path.read_text(encoding="utf-8")) for path in paths}
        problems = {str(path): errors for path, payload in payloads.items()
                    if (errors := validate_file(db, payload))}
        if problems:
            raise BatchError(json.dumps(problems, indent=1, ensure_ascii=False))
        apply_fees_ngos(db)
        today = datetime.date.today().isoformat()
        totals = {"course_fees": 0, "institute_fees": 0, "skipped_below_floor": 0}
        for payload in payloads.values():
            for key, count in load_file(db, payload, default_confidence, today, min_confidence).items():
                totals[key] += count
        if sheet is not None:
            sheet.parent.mkdir(parents=True, exist_ok=True)
            with sheet.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS, lineterminator="\n")
                writer.writeheader()
                for payload in payloads.values():
                    writer.writerows(verification_rows(db, payload))
        if write:
            db.commit()
        else:
            db.rollback()
        return {**totals, "files": len(payloads), "written": write}
    finally:
        db.close()
        if scratch is not None:
            scratch.cleanup()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--write", action="store_true", help="commit (default is a dry run)")
    parser.add_argument("--confidence", choices=CONFIDENCES, default="medium")
    parser.add_argument("--sheet", type=Path, help="write a CSV worksheet for independent verification")
    parser.add_argument("--min-confidence", choices=CONFIDENCES, default="low",
                        help="skip fees below this confidence (use 'high' for the shipped database)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = load_batch(args.files, args.database, args.write, args.confidence, args.sheet,
                            args.min_confidence)
    except BatchError as error:
        print(f"nothing loaded; fix these first:\n{error}", file=sys.stderr)
        return 1
    print(f"{result['course_fees']} course fees, {result['institute_fees']} institute fees from "
          f"{result['files']} files " + ("WRITTEN" if result["written"] else "(dry run, nothing written)")
          + (f"; {result['skipped_below_floor']} skipped below --min-confidence" if result["skipped_below_floor"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
