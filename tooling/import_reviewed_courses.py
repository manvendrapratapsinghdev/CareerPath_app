#!/usr/bin/env python3
"""Add the reviewed research courses of institutes the app already lists.

Only courses marked ``approved`` in the review file are added, each with the
``_partial_list`` status because the research did not cover the whole
catalogue. An institute that already has other courses is refused: a partial
list must not be mixed into a full one. Courses added earlier are updated, so a
corrected review file can be applied again.

Dry run by default. Usage: python3 tooling/import_reviewed_courses.py [--apply]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from domain_tiers import assign_tiers

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = ROOT / "assets/data/career_path.db"
DEFAULT_SOURCE = ROOT / "research/release_c_courses.json"
FIELDS = ("name", "level", "credential", "specialization", "duration", "mode", "eligibility",
          "official_course_url")


def add_courses(connection: sqlite3.Connection, courses: list[dict]) -> int:
    approved = [course for course in courses if course["review"] == "approved"]
    names = dict(connection.execute("SELECT id, name FROM institutes"))
    slugs = dict(connection.execute("SELECT id, slug FROM career_nodes"))
    owners = dict(connection.execute("SELECT source_id, institute_id FROM institute_courses"))
    ours = {course["course_id"] for course in approved}
    busy = {institute for source_id, institute in owners.items() if source_id not in ours}
    added = 0
    for course in approved:
        source_id, institute = course["course_id"], course["institute_id"]
        if names.get(institute) != course["institute_name"]:
            raise ValueError(f"{source_id}: institute {institute} is not {course['institute_name']!r}")
        if institute in busy:
            raise ValueError(f"{source_id}: institute {institute} already has other courses")
        values = [course.get(field) for field in FIELDS]
        if source_id in owners:
            connection.execute(f"UPDATE institute_courses SET {', '.join(f'{field} = ?' for field in FIELDS)} "
                               "WHERE source_id = ?", (*values, source_id))
            course_row = connection.execute("SELECT id FROM institute_courses WHERE source_id = ?",
                                            (source_id,)).fetchone()[0]
            # Without careers here, link_course_careers.py decides them.
            if course["career_nodes"]:
                connection.execute("DELETE FROM course_career_nodes WHERE course_id = ?", (course_row,))
        else:
            course_row = connection.execute(
                f"INSERT INTO institute_courses (source_id, institute_id, {', '.join(FIELDS)}, "
                f"verification_status, mapping_gap) VALUES ({', '.join('?' * (len(FIELDS) + 4))})",
                (source_id, institute, *values,
                 f"{course['verification_status']}_partial_list", course.get("mapping_gap"))).lastrowid
            added += 1
        for node in course["career_nodes"]:
            if slugs.get(node["node_id"]) != node["slug"]:
                raise ValueError(f"{source_id}: career {node['node_id']} is not {node['slug']!r}")
            connection.execute("INSERT INTO course_career_nodes VALUES (?, ?, ?, ?, ?)",
                               (course_row, node["node_id"], node["relation"], node["confidence"],
                                node["mapping_status"]))
            connection.execute("INSERT OR IGNORE INTO node_institutes VALUES (?, ?)",
                               (node["node_id"], institute))
    return added


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    connection = sqlite3.connect(args.database)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            added = add_courses(connection, json.loads(args.source.read_text(encoding="utf-8"))["courses"])
            assign_tiers(connection)
            if not args.apply:
                connection.rollback()
        print(f"{added} courses {'added' if args.apply else 'to add (dry run)'}")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
