#!/usr/bin/env python3
"""Link reviewed courses to careers, or store why no career fits.

Reads the decisions in the review file. A course that already leads to other
careers is refused, so an earlier review is never overwritten.

Dry run by default. Usage: python3 tooling/link_course_careers.py [--apply]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from domain_tiers import assign_tiers

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = ROOT / "assets/data/career_path.db"
DEFAULT_SOURCE = ROOT / "research/release_c_course_careers.json"


def link(connection: sqlite3.Connection, courses: list[dict]) -> int:
    slugs = dict(connection.execute("SELECT id, slug FROM career_nodes"))
    linked = 0
    for course in courses:
        source_id, careers = course["course_id"], course.get("careers", [])
        if bool(careers) == bool(course.get("reason")):
            raise ValueError(f"{source_id}: give careers or a reason")
        row = connection.execute("SELECT id, institute_id, name FROM institute_courses WHERE source_id = ?",
                                 (source_id,)).fetchone()
        if row is None or row[1:] != (course["institute_id"], course["name"]):
            raise ValueError(f"{source_id}: not the reviewed course")
        wanted = {career["node_id"] for career in careers}
        stored = {node for (node,) in connection.execute(
            "SELECT node_id FROM course_career_nodes WHERE course_id = ?", (row[0],))}
        if stored and stored != wanted:
            raise ValueError(f"{source_id}: already leads to other careers")
        connection.execute("UPDATE institute_courses SET mapping_gap = ? WHERE id = ?", (course.get("reason"), row[0]))
        if stored or not careers:
            continue
        for career in careers:
            if slugs.get(career["node_id"]) != career["slug"]:
                raise ValueError(f"{source_id}: career {career['node_id']} is not {career['slug']!r}")
            relation = "direct_discipline" if career["confidence"] == "high" else "closest_specialization"
            connection.execute("INSERT INTO course_career_nodes VALUES (?, ?, ?, ?, 'reviewed_against_local_tree')",
                               (row[0], career["node_id"], relation, career["confidence"]))
            connection.execute("INSERT OR IGNORE INTO node_institutes VALUES (?, ?)", (career["node_id"], row[1]))
        linked += 1
    return linked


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
            linked = link(connection, json.loads(args.source.read_text(encoding="utf-8"))["courses"])
            assign_tiers(connection)
            if not args.apply:
                connection.rollback()
        print(f"{linked} courses {'linked' if args.apply else 'to link (dry run)'}")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
