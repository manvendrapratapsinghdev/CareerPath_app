#!/usr/bin/env python3
"""Merge institutes that are in the database twice under two research source ids (plan T0.1).

load_family_batch.merge_into refuses to merge two rows that both carry a research
source_id, because the importer looks rows up by it and would bring the dropped
row back. cleanup_institutes.py refuses classified rows. So the pairs that remain
are listed here and each is checked by hand first.

Acharya Narendra Deva University of Agriculture and Technology (Kumarganj,
Ayodhya) is the only pair so far. Rows 674 and 714 have the same 102 courses
(same names, same official URLs), the same campus place and the same NIRF ranks.
Row 714 is kept: it holds the ICAR verification, the tier rows and the clean name.
The dropped row's own data is handled like this:

  courses          the specialization is copied where the kept course has none
                   (51 courses); every other field and every career-node link of
                   the kept course stays. The dropped courses are deleted.
  categories, NIRF matches, anything else without a counterpart  moved to the kept row
  node links, campus, classification  deleted (the kept row has its own; the node
                   links are derived from the course mappings that are not kept)

Re-running the research import for the dropped row's source id would recreate it.

REIMPORTED lists the pairs where the older row has no research source_id and the
2026-11 import added the institute again. Nothing is lost: load_family_batch.merge_into
moves the courses and links to the older row, which also takes the source id, so a
re-import finds it, plus the newer checked website and the district.

CLEANED corrects four imported names. One also held a phone number in its source id
and in its courses' source ids, so a re-import of that record would add it again
(the importer then warns).

A fix is refused when a name differs, when the rows share no campus place, or
when a course of the dropped row has no counterpart in the kept row. A table that
references institutes and is not listed below stops the run, so a new table never
loses or duplicates data silently. Dry run by default and rolled back; --write commits.

Usage:
  python3 tooling/merge_duplicate_institutes.py [--database path]            # dry run
  python3 tooling/merge_duplicate_institutes.py [--database path] --write    # commit
"""

from __future__ import annotations

import argparse
import datetime
import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from load_family_batch import DEFAULT_DATABASE, BatchError, institute_references, merge_into


@dataclass(frozen=True)
class Merge:
    """Fold institute [drop_id] into [keep_id]."""

    keep_id: int
    keep_name: str
    drop_id: int
    drop_name: str


MERGES: tuple[Merge, ...] = (
    Merge(714, "Acharya Narendra Deva University of Agriculture and Technology",
          674, "Acharya Narendra Deva University of Agriculture & Technology, Kumarganj, Ayodhya"),
)

REIMPORTED: tuple[Merge, ...] = (
    Merge(175, "Symbiosis Law School", 1069, "Symbiosis Law School, Pune"),
    Merge(148, "Symbiosis Institute of Business Management (SIBM)",
          1070, "Symbiosis Institute of Business Management"),
    Merge(768, "Indian Institute of Science Education and Research Pune",
          1071, "Indian Institute of Science Education & Research Pune"),
    Merge(209, "Tata Institute of Fundamental Research (TIFR)",
          1088, "Tata Institute of Fundamental Research"),
    Merge(1033, "Dr. Panjabrao Deshmukh Krishi Vidyapeeth",
          1095, "Dr. Punjabrao Deshmukh Krishi Vidyapeeth"),
    Merge(987, "National Law University of Meghalaya",
          1111, "The National Law University of Meghalaya"),
)

# (id, city, corrected name, corrected source id)
CLEANED = (
    (685, "Muzaffarnagar", "C.C.R.D. College, Muzaffarnagar", "c-c-r-d-college-muzaffarnagar"),
    (673, "Indore", "School of Computer and Electronics, IPS Academy, Indore",
     "school-of-computer-and-electronics-ips-academy-rajendra-nagar-a-b-road-indore-452012"),
    (576, "Jaipur", "St. Wilfred's P. G. College", "st-wilfred-s-p-g-college"),
    (1078, "Nashik", "Mumbai Education Trust's College of Pharmacy",
     "nirf-mumbai-education-trust-s-college-of-pharmacy"),
)

# (table, column) pairs that point at institutes(id). Every pair must be listed.
MOVED = {
    ("institute_categories", "institute_id"),
    ("institute_rankings", "institute_id"),
    ("institute_verifications", "institute_id"),
    ("institute_accreditations", "institute_id"),
    ("institute_domain_tiers", "institute_id"),
    ("nirf_2025_institute_matches", "institute_id"),
    ("institute_classification", "parent_institute_id"),
}
DISCARDED = {
    ("institute_courses", "institute_id"),
    ("node_institutes", "institute_id"),
    ("campuses", "institute_id"),
    ("institute_classification", "institute_id"),
}

def _level(alias: str) -> str:
    """Levels are stored as 'Postgraduate Diploma' in one batch and 'postgraduate_diploma' in another."""
    return f"lower(replace({alias}.level, ' ', '_'))"


def _name(connection: sqlite3.Connection, institute_id: int) -> str | None:
    row = connection.execute("SELECT name FROM institutes WHERE id = ?", (institute_id,)).fetchone()
    return None if row is None else row[0]


def _unmatched_courses(connection: sqlite3.Connection, keep: int, drop: int) -> list[str]:
    return [row[0] for row in connection.execute(
        f"SELECT d.name FROM institute_courses d WHERE d.institute_id = ? AND NOT EXISTS ("
        f"SELECT 1 FROM institute_courses k WHERE k.institute_id = ? AND lower(k.name) = lower(d.name) "
        f"AND {_level('k')} = {_level('d')})", (drop, keep))]


def _merge(connection: sqlite3.Connection, merge: Merge, verified_at: str) -> str:
    keep, drop = merge.keep_id, merge.drop_id
    unknown = set(institute_references(connection)) - MOVED - DISCARDED
    if unknown:
        raise BatchError(f"tables that reference institutes are not handled: {sorted(unknown)}")

    # The kept course is the outer row (institute_courses); d is its counterpart in the duplicate.
    same_course = (f"d.institute_id = ? AND lower(d.name) = lower(institute_courses.name) "
                   f"AND {_level('d')} = {_level('institute_courses')}")
    filled = connection.execute(
        f"UPDATE institute_courses SET specialization = ("
        f"SELECT d.specialization FROM institute_courses d WHERE {same_course}) "
        f"WHERE institute_id = ? AND trim(ifnull(specialization, '')) = '' AND EXISTS ("
        f"SELECT 1 FROM institute_courses d WHERE {same_course} AND trim(ifnull(d.specialization, '')) <> '')",
        (drop, keep, drop)).rowcount

    source_id = connection.execute("SELECT source_id FROM institutes WHERE id = ?", (drop,)).fetchone()[0]
    connection.execute("DELETE FROM course_career_nodes WHERE course_id IN "
                       "(SELECT id FROM institute_courses WHERE institute_id = ?)", (drop,))
    for table, column in sorted(MOVED):
        connection.execute(f"UPDATE OR IGNORE {table} SET {column} = ? WHERE {column} = ?", (keep, drop))
    for table, column in sorted(MOVED | DISCARDED):
        connection.execute(f"DELETE FROM {table} WHERE {column} = ?", (drop,))
    connection.execute("DELETE FROM institutes WHERE id = ?", (drop,))

    note = (f"Merged the duplicate row {drop} '{merge.drop_name}' (source id {source_id}) into this one by "
            f"tooling/merge_duplicate_institutes.py on {verified_at}; courses and career-node links of this row "
            f"were kept, {filled} specializations were copied from the duplicate.")
    connection.execute(
        "UPDATE institute_classification SET notes = "
        "CASE WHEN notes IS NULL OR notes = '' THEN ? ELSE notes || char(10) || ? END "
        "WHERE institute_id = ?", (note, note, keep))
    return f"{merge.drop_name} ({drop}) -> {merge.keep_name} ({keep}), {filled} specializations copied"


def _merge_reimported(connection: sqlite3.Connection, merge: Merge) -> str:
    website, district = connection.execute(
        "SELECT website, district FROM institutes WHERE id = ?", (merge.drop_id,)).fetchone()
    merge_into(connection, merge.keep_id, merge.drop_id)
    connection.execute("UPDATE institutes SET website = COALESCE(?, website), district = COALESCE(district, ?) WHERE id = ?",
                       (website, district, merge.keep_id))
    return f"{merge.drop_name} ({merge.drop_id}) -> {merge.keep_name} ({merge.keep_id})"


def _clean_names(connection: sqlite3.Connection) -> list[int]:
    """Ids of the rows corrected. The old text is not printed: it can hold contact details."""
    return [
        institute_id for institute_id, city, name, source_id in CLEANED
        if connection.execute(
            "UPDATE institutes SET name = ?, source_id = ? WHERE id = ? AND lower(city) = lower(?) "
            "AND (name <> ? OR source_id <> ?)",
            (name, source_id, institute_id, city, name, source_id)).rowcount
    ]


def _clean_course_ids(connection: sqlite3.Connection) -> int:
    """Take the phone number out of institute 685's course source ids; count the rows changed."""
    return connection.execute(
        "UPDATE institute_courses SET source_id = 'c-c-r-d-college-muzaffarnagar' "
        "|| substr(source_id, instr(source_id, '-ccrd-')) "
        "WHERE institute_id = 685 AND source_id LIKE 'c-c-r-d-college-muzaffarnagar-mob-no-%-ccrd-%'").rowcount


def apply(connection: sqlite3.Connection, verified_at: str) -> dict[str, list[str]]:
    """Apply every merge that is still needed. Refused merges are listed, nothing else changes."""
    report: dict[str, list[str]] = {"merged": [], "already_applied": [], "refused": []}
    for merge in MERGES + REIMPORTED:
        label = f"{merge.drop_id} -> {merge.keep_id}"
        if _name(connection, merge.keep_id) != merge.keep_name:
            report["refused"].append(f"{label}: the row to keep has no institute with this id and name")
            continue
        if _name(connection, merge.drop_id) is None:
            report["already_applied"].append(label)
            continue
        if _name(connection, merge.drop_id) != merge.drop_name:
            report["refused"].append(f"{label}: the duplicate is now named '{_name(connection, merge.drop_id)}'")
            continue
        if merge in REIMPORTED:
            report["merged"].append(_merge_reimported(connection, merge))
            continue
        if connection.execute(
                "SELECT 1 FROM campuses a JOIN campuses b ON a.place_id = b.place_id "
                "WHERE a.institute_id = ? AND b.institute_id = ?", (merge.keep_id, merge.drop_id)).fetchone() is None:
            report["refused"].append(f"{label}: the rows share no campus place")
            continue
        unmatched = _unmatched_courses(connection, merge.keep_id, merge.drop_id)
        if unmatched:
            report["refused"].append(f"{label}: {len(unmatched)} courses of the duplicate have no counterpart, "
                                     f"first '{unmatched[0]}'")
            continue
        report["merged"].append(_merge(connection, merge, verified_at))
    report["cleaned"] = [str(institute_id) for institute_id in _clean_names(connection)]
    report["cleaned_course_ids"] = [str(_clean_course_ids(connection))]

    problems = connection.execute("PRAGMA foreign_key_check").fetchall()
    if problems:
        raise BatchError(f"foreign key problems: {problems[:5]}")
    return report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--write", action="store_true",
                        help="commit the changes (default: dry run, rolled back)")
    parser.add_argument("--verified-at", default=datetime.date.today().isoformat())
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    connection = sqlite3.connect(args.database)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.execute("BEGIN")
        report: dict[str, Any] = apply(connection, args.verified_at)
        if args.write:
            connection.commit()
        else:
            connection.rollback()
    except (BatchError, sqlite3.Error) as error:
        connection.rollback()
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    finally:
        connection.close()
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print("written" if args.write else "(dry run: nothing written; add --write to commit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
