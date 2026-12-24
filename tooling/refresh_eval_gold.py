#!/usr/bin/env python3
"""Work out the answers to an existing evaluation question set again.

The questions stay the same. Only the place questions get new answers, from SQL
over the current database, because imports add and move institutes. The result
is a new file, so earlier scores keep the answers they were measured with.

Usage: python3 tooling/refresh_eval_gold.py research/eval/questions.json --out <new file> [--as-of <date>]
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import re
import sqlite3
from pathlib import Path

from build_eval_set import COURSE_KEYWORDS, DEFAULT_DATABASE, connect_readonly, norm_city, sha256, squash

PLACE_CATEGORIES = {"city_colleges", "state_colleges", "course_in_place", "no_coverage"}
TABLES = {"institute": ("institutes", "id"), "book": ("books", "id"), "career_node": ("career_nodes", "slug")}


def institute_places(con: sqlite3.Connection) -> dict[int, tuple[set[str], set[str]]]:
    """Each institute's states, and its cities and districts, from its record and its campuses."""
    places: dict[int, tuple[set[str], set[str]]] = {}
    for row in con.execute("SELECT id, state, city, district FROM institutes"):
        places[row["id"]] = ({row["state"]}, {norm_city(row["city"]), norm_city(row["district"])} - {""})
    for row in con.execute(
            "SELECT c.institute_id, s.name AS state, p.name AS place, d.name AS district FROM campuses c "
            "JOIN places p ON p.id = c.place_id JOIN districts d ON d.lgd_code = p.district_lgd "
            "JOIN states s ON s.code = d.state_code"):
        states, towns = places[row["institute_id"]]
        states.add(row["state"])
        towns.update({norm_city(row["place"]), norm_city(row["district"])})
    return places


def refresh(con: sqlite3.Connection, questions: list[dict]) -> list[dict]:
    places = institute_places(con)
    states = [row["name"] for row in con.execute("SELECT name FROM states")]
    courses = collections.defaultdict(list)
    for row in con.execute("SELECT institute_id, name FROM institute_courses"):
        courses[row["institute_id"]].append(squash(row["name"]))
    out = []
    for question in questions:
        if question["category"] not in PLACE_CATEGORIES:
            for source in (question.get("gold") or {}).get("any", []):
                kind, key = source.split(":", 1)
                table, column = TABLES[kind]
                if not con.execute(f"SELECT 1 FROM {table} WHERE {column} = ?", (key,)).fetchone():
                    raise ValueError(f"{question['id']}: {source} is no longer in the database")
            out.append(question)
            continue
        asked = squash(question["query"])
        old = question["gold"].get("within", [])
        named = [state for state in states if squash(state) in asked]
        if question["category"] in {"state_colleges", "no_coverage"}:
            within = [i for i, (where, _) in places.items() if where & set(named)]
        else:
            state = collections.Counter(s for i in old if i in places for s in places[i][0]).most_common(1)[0][0]
            towns = {town for where, names in places.values() if state in where for town in names
                     if town in norm_city_text(asked)}
            town = max(towns, key=len) if towns else None
            within = [i for i, (where, names) in places.items() if state in where and town in names] or old
        wanted = next((needles for keyword, needles in COURSE_KEYWORDS.items()
                       if re.search(rf"(^|\s){re.escape(keyword)}(\s|$)", question["query"])), None)
        found = [i for i in within if wanted is None or any(n in name for name in courses[i] for n in wanted)]
        fresh = {key: value for key, value in question.items() if key not in {"gold", "expect", "notes"}}
        if found:
            fresh["gold"] = {"any": [f"institute:{i}" for i in sorted(found)], "within": sorted(within)}
            if question["category"] == "no_coverage":
                fresh["category"] = "course_in_place"
                fresh["notes"] = "Had no matching institute when the question was written; later imports added one"
        else:
            fresh |= {"gold": {"within": []}, "expect": {"should_say_no_coverage": True},
                      "notes": question.get("notes", "")}
        same = all(set(question["gold"].get(key, [])) == set(fresh["gold"].get(key, [])) for key in ("any", "within"))
        out.append(question if same else fresh)
    return out


def norm_city_text(asked: str) -> str:
    return asked.replace("allahabad", "allahabadprayagraj").replace("bangalore", "bangalorebengaluru")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--as-of", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    if args.out.resolve() == args.questions.resolve():
        parser.error("--out must be a new file")
    payload = json.loads(args.questions.read_text(encoding="utf-8"))
    con = connect_readonly(args.database)
    try:
        questions = refresh(con, payload["questions"])
    finally:
        con.close()
    meta = payload["meta"]
    payload = {"meta": meta | {
        "as_of": args.as_of, "database_sha256": sha256(args.database),
        "categories": dict(collections.Counter(q["category"] for q in questions)),
        "refreshed_from": {"file": args.questions.name, "as_of": meta["as_of"],
                           "database_sha256": meta["database_sha256"]}}, "questions": questions}
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{sum(a != b for a, b in zip(json.loads(args.questions.read_text())['questions'], questions))} of "
          f"{len(questions)} answers changed -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
