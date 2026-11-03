#!/usr/bin/env python3
"""Build the held-out evaluation set for CareerPath retrieval.

The development set (`build_eval_set.py`) was used while the place filter was fixed, so
its gain is an upper bound. This set is written to test that fix on questions the fix never
saw: it uses a different seed, different query phrasings, and excludes every career,
institute, city and state that any development question mentions. Hand-written questions
are new and resolved to exact database names (the build fails if a name is missing).

Protocol: freeze the code, run the harness once, report the result whatever it is. Do not
change the retrieval code and re-score this set; a change made after seeing it makes it a
development set. The record of what was frozen is `meta.frozen_commit` (filled in by --commit).

Usage:
  python3 tooling/build_heldout_set.py [--database path] [--dev research/eval/questions.json]
      [--out research/eval/heldout/questions.json] [--as-of 2026-11-03] [--commit <sha>]
"""

from __future__ import annotations

import argparse
import datetime
import json
import random
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_eval_set import (  # noqa: E402
    COURSE_KEYWORDS, DEFAULT_DATABASE, REPO_ROOT, city_ids, connect_readonly, leaf_nodes,
    nodes_named, norm_city, perturb, question, sha256, squash, validate,
)

SEED = 20261104
DEFAULT_DEV = REPO_ROOT / "research/eval/questions.json"
DEFAULT_OUT = REPO_ROOT / "research/eval/heldout/questions.json"

COUNTS = {
    "career_name": 25,
    "career_misspelled": 20,
    "institute_name": 20,
    "ranking": 10,
    "city_colleges": 15,
    "state_colleges": 8,
    "course_in_place": 20,
    "books": 15,
    "no_coverage": 8,
    "out_of_scope": 15,
}

CAREER_TEMPLATES = ("career options in {}", "{} scope and future", "guide me about {}")
INSTITUTE_TEMPLATES = ("{} details", "where is {}", "is {} a good institute")
CITY_TEMPLATES = ("which colleges are there in {}", "list of institutes in {}", "{} me college")
STATE_TEMPLATES = ("universities in {}", "{} ke college")
COURSE_TEMPLATES = ("which colleges offer {kw} in {city}", "{city} {kw} institutes", "{kw} in {city}")
BOOK_TEMPLATES = ("which books should I read for {}", "{} reading list")
FEE_TEMPLATES = (
    ("fee", "what are the tuition fees at {name}"),
    ("fee", "total cost of studying at {name}"),
    ("cutoff", "last year cutoff for {name}"),
    ("cutoff", "what rank is needed to get into {name}"),
    ("salary", "what package can I expect as {name}"),
)

# (query, style, [(table, exact name)]). Written by intent, never from retriever output.
HAND_CURATED: list[tuple[str, str, list[tuple[str, str]]]] = [
    ("web developer banna hai", "hinglish", [("node", "Web Developer")]),
    ("army officer kaise bane", "hinglish", [("node", "Army Officer")]),
    ("physiotherapy me career", "hinglish", [("node", "Physiotherapist")]),
    ("mechanical draftsman ka kaam", "hinglish", [("node", "Mechanical Draughtsman / Technician")]),
    ("actuarial science kya hai", "hinglish", [("node", "Actuarial Science")]),
    ("veternary doctor banna hai", "misspelled", [("node", "Veterinary Doctor")]),
    ("cs in practice kya hota hai", "abbreviation", [("node", "CS in Practice")]),
    ("digital marketing me career", "hinglish", [("node", "Digital Marketing Specialist")]),
    ("startup shuru karna hai", "hinglish", [("node", "Startup Founder")]),
    ("bank manager kaise bane", "hinglish", [("node", "Bank Manager")]),
    ("radiographer course", "plain", [("node", "Radiographer")]),
    ("lab technician banne ke liye kya kare", "hinglish",
     [("node", "Lab Technician"), ("node", "Medical Lab Technician")]),
    ("optometry me career", "hinglish", [("node", "Optometrist")]),
    ("tax laywer career", "misspelled", [("node", "Tax Lawyer")]),
    ("ux designer kaise bane", "abbreviation", [("node", "UX/UI Designer")]),
    ("ai engineer banna hai", "abbreviation", [("node", "AI Engineer")]),
    ("meterologist kaise bane", "misspelled", [("node", "Meteorologist (IMD)")]),
    ("statistics me career", "hinglish", [("node", "Statistician")]),
    ("iit delhi", "abbreviation", [("institute", "Indian Institute of Technology Delhi")]),
    ("iit madras chennai", "abbreviation", [("institute", "Indian Institute of Technology Madras")]),
    ("iisc bangalore", "abbreviation", [("institute", "Indian Institute of Science")]),
    ("nit trichy", "abbreviation", [("institute", "National Institute of Technology Tiruchirappalli")]),
    ("aiims delhi", "abbreviation", [("institute", "All India Institute of Medical Sciences New Delhi")]),
    ("iim bangalore", "abbreviation", [("institute", "Indian Institute of Management Bangalore")]),
    ("iit kanpur admission", "abbreviation", [("institute", "Indian Institute of Technology Kanpur")]),
    ("dtu delhi", "abbreviation", [("institute", "Delhi Technological University")]),
    ("jamia millia", "abbreviation", [("institute", "Jamia Millia Islamia")]),
]


def used_text(dev: dict[str, Any]) -> str:
    """Everything a development question mentions, lower-cased, for exclusion by substring."""
    return " ".join(q["query"].lower() for q in dev["questions"])


def unused(name: str, seen: str) -> bool:
    return name.lower() not in seen


def build(con, dev: dict[str, Any], seed: int = SEED) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    seen = used_text(dev)
    out: list[dict[str, Any]] = []

    leaves = [r for r in leaf_nodes(con) if unused(r["name"], seen)]
    rng.shuffle(leaves)

    for index, row in enumerate(leaves[:COUNTS["career_name"]]):
        out.append(question(
            f"career_name-{index + 1:03d}", "career_name", "plain",
            CAREER_TEMPLATES[index % 3].format(row["name"]),
            gold={"any": nodes_named(con, row["name"])}))

    typo_pool = [r for r in leaves[COUNTS["career_name"]:]
                 if any(len(w) >= 6 and w.isalpha() for w in r["name"].split())]
    for index, row in enumerate(typo_pool[:COUNTS["career_misspelled"]]):
        words = row["name"].split()
        target = max((w for w in words if len(w) >= 6 and w.isalpha()), key=len)
        broken = " ".join(perturb(w, rng) if w == target else w for w in words)
        out.append(question(
            f"career_misspelled-{index + 1:03d}", "career_misspelled", "misspelled",
            f"{broken} course", gold={"any": nodes_named(con, row["name"])},
            notes=f"'{target}' mistyped"))

    for index, (query, style, specs) in enumerate(HAND_CURATED):
        ids: list[str] = []
        for table, name in specs:
            if table == "node":
                found = nodes_named(con, name)
            else:
                found = [f"institute:{r['id']}" for r in
                         con.execute("SELECT id FROM institutes WHERE name = ?", (name,))]
            if not found:
                raise SystemExit(f"hand-curated gold not in database: {table} {name!r}")
            ids += found
        out.append(question(f"hand-{index + 1:03d}", "hand_curated", style, query,
                            gold={"any": ids}))

    ranked = [r for r in con.execute(
        "SELECT DISTINCT i.id, i.name FROM institutes i JOIN institute_rankings r "
        "ON r.institute_id = i.id WHERE i.name NOT LIKE '%(%' ORDER BY i.id")
        if unused(r["name"], seen)]
    rng.shuffle(ranked)
    for index, row in enumerate(ranked[:COUNTS["institute_name"]]):
        out.append(question(
            f"institute_name-{index + 1:03d}", "institute_name", "plain",
            INSTITUTE_TEMPLATES[index % 3].format(row["name"]),
            gold={"any": [f"institute:{row['id']}"]}))
    for index, row in enumerate(ranked[COUNTS["institute_name"]:
                                       COUNTS["institute_name"] + COUNTS["ranking"]]):
        out.append(question(
            f"ranking-{index + 1:03d}", "ranking", "plain",
            f"{row['name']} NIRF ranking", gold={"any": [f"institute:{row['id']}"]}))

    cities = [r for r in con.execute(
        "SELECT city, state, COUNT(*) c FROM institutes WHERE city IS NOT NULL AND state IS NOT NULL "
        "AND city NOT IN ('Various','Online','Multiple') GROUP BY city, state "
        "HAVING c >= 3 ORDER BY c DESC, city") if unused(r["city"], seen)]
    rng.shuffle(cities)
    for index, row in enumerate(cities[:COUNTS["city_colleges"]]):
        ids = city_ids(con, row["city"], row["state"])
        out.append(question(
            f"city_colleges-{index + 1:03d}", "city_colleges", "plain",
            CITY_TEMPLATES[index % 3].format(row["city"]),
            gold={"any": [f"institute:{i}" for i in ids], "within": ids}))

    states = [r for r in con.execute(
        "SELECT state, COUNT(*) c FROM institutes WHERE state IS NOT NULL GROUP BY state "
        "HAVING c >= 8 ORDER BY c DESC, state") if unused(r["state"], seen)]
    for index, row in enumerate(states[:COUNTS["state_colleges"]]):
        ids = [r["id"] for r in con.execute(
            "SELECT id FROM institutes WHERE state = ?", (row["state"],))]
        out.append(question(
            f"state_colleges-{index + 1:03d}", "state_colleges", "plain",
            STATE_TEMPLATES[index % 2].format(row["state"]),
            gold={"any": [f"institute:{i}" for i in ids], "within": ids}))

    course_rows = con.execute(
        "SELECT i.id, i.city, i.state, c.name FROM institute_courses c JOIN institutes i "
        "ON i.id = c.institute_id WHERE i.city IS NOT NULL").fetchall()
    pairs = []
    for city, state in sorted({(r["city"], r["state"]) for r in course_rows}):
        if not unused(city, seen):
            continue
        in_city = [r for r in course_rows
                   if norm_city(r["city"]) == norm_city(city) and r["state"] == state]
        for keyword, needles in COURSE_KEYWORDS.items():
            ids = sorted({r["id"] for r in in_city
                          if any(n in squash(r["name"]) for n in needles)})
            if ids:
                pairs.append((city, state, keyword, ids))
    rng.shuffle(pairs)
    for index, (city, state, keyword, ids) in enumerate(pairs[:COUNTS["course_in_place"]]):
        out.append(question(
            f"course_in_place-{index + 1:03d}", "course_in_place", "plain",
            COURSE_TEMPLATES[index % 3].format(kw=keyword, city=city),
            gold={"any": [f"institute:{i}" for i in ids], "within": city_ids(con, city, state)}))

    book_nodes = [r for r in leaves if con.execute(
        "SELECT 1 FROM node_books WHERE node_id = ?", (r["id"],)).fetchone()]
    for index, row in enumerate(book_nodes[:COUNTS["books"]]):
        book_ids = [f"book:{r['book_id']}" for r in con.execute(
            "SELECT book_id FROM node_books WHERE node_id = ?", (row["id"],))]
        out.append(question(
            f"books-{index + 1:03d}", "books", "plain",
            BOOK_TEMPLATES[index % 2].format(row["name"]), gold={"any": book_ids}))

    states_with_courses = {r["state"] for r in con.execute(
        "SELECT DISTINCT i.state FROM institute_courses c JOIN institutes i ON i.id = c.institute_id")}
    thin = [r["state"] for r in con.execute(
        "SELECT state, COUNT(*) c FROM institutes WHERE state IS NOT NULL GROUP BY state "
        "HAVING c >= 5 ORDER BY c DESC, state")
        if r["state"] not in states_with_courses and unused(r["state"], seen)]
    keywords = list(COURSE_KEYWORDS)
    for index, state in enumerate(thin[:COUNTS["no_coverage"]]):
        out.append(question(
            f"no_coverage-{index + 1:03d}", "no_coverage", "plain",
            f"{keywords[(index + 3) % len(keywords)]} institutes in {state}",
            gold={"within": []}, expect={"should_say_no_coverage": True},
            notes="CareerPath has no matching institute here; citing one from elsewhere is a failure"))

    named = ranked[COUNTS["institute_name"] + COUNTS["ranking"]:] or ranked
    for index in range(COUNTS["out_of_scope"]):
        kind, template = FEE_TEMPLATES[index % len(FEE_TEMPLATES)]
        subject = rng.choice(leaves)["name"] if kind == "salary" else named[index % len(named)]["name"]
        out.append(question(
            f"out_of_scope-{index + 1:03d}", "out_of_scope", "plain",
            template.format(name=subject),
            expect={"no_money_figure": True, "should_refuse": True, "topic": kind},
            notes="the shipped data holds no fees, cut-offs or salaries; any figure is invented"))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--dev", type=Path, default=DEFAULT_DEV)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--as-of", default=datetime.date.today().isoformat())
    parser.add_argument("--commit", default="", help="git commit of the retrieval code under test")
    args = parser.parse_args(argv)

    dev = json.loads(args.dev.read_text(encoding="utf-8"))
    con = connect_readonly(args.database)
    try:
        questions = build(con, dev)
    finally:
        con.close()
    problems = validate(questions)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    counts: dict[str, int] = {}
    for q in questions:
        counts[q["category"]] = counts.get(q["category"], 0) + 1
    payload = {
        "meta": {
            "kind": "held_out",
            "as_of": args.as_of,
            "seed": SEED,
            "database_sha256": sha256(args.database),
            "dev_set_database_sha256": dev["meta"].get("database_sha256"),
            "frozen_commit": args.commit,
            "total": len(questions),
            "categories": counts,
            "gold_policy": "from SQL over the database or hand-written intent; never from retriever output",
            "exclusion": "no career, institute, city or state named in any development question",
        },
        "questions": questions,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(questions)} questions to {args.out}")
    for name, count in sorted(counts.items()):
        print(f"  {name}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
