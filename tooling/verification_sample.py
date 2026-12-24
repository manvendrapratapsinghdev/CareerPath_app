#!/usr/bin/env python3
"""Draw a reproducible sample of the dataset for human verification, then score it.

The LLM agents that built the institute and course rows were never checked for
accuracy. This tool measures that: `sample` writes blank review sheets, a person
opens each source and fills the verdict columns, and `score` turns the filled
sheets into precision with 95% Wilson intervals. The database is opened
read-only and the seed is fixed, so the same database gives the same sample.

Sheets (research/eval/verification/):
  institutes.csv  100 institutes, half agent-researched (source_id set), half legacy
  courses.csv     100 courses, at least 20 from "verified_programme_family"
  links.csv       100 career-path to institute links (no provenance exists for these)

Verdicts: correct | incorrect | cannot_check. Anything else is rejected by `score`.

Usage:
  python3 tooling/verification_sample.py sample [--database path] [--out-dir dir] [--size 100]
  python3 tooling/verification_sample.py score  [--dir research/eval/verification]
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"
DEFAULT_DIR = REPO_ROOT / "research/eval/verification"
SEED = 20261103
VERDICTS = ("correct", "incorrect", "cannot_check")

SHEETS = {
    "institutes": ("v_identity", "v_website", "v_type_group"),
    "courses": ("v_exists", "v_level_duration"),
    "links": ("v_relevant",),
}
REVIEW_COLUMNS = ("reviewer", "notes")


def wilson(correct: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion; (0, 0) when there is no data."""
    if total == 0:
        return 0.0, 0.0
    p = correct / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def connect_readonly(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def institute_rows(con: sqlite3.Connection, size: int, rng: random.Random) -> list[dict]:
    legacy = con.execute(
        "SELECT i.*, c.group_code, c.family_slug, c.source_url AS class_source FROM institutes i "
        "LEFT JOIN institute_classification c ON c.institute_id = i.id "
        "WHERE i.source_id IS NULL AND i.name NOT LIKE '%(%' ORDER BY i.id").fetchall()
    agent = con.execute(
        "SELECT i.*, c.group_code, c.family_slug, c.source_url AS class_source FROM institutes i "
        "LEFT JOIN institute_classification c ON c.institute_id = i.id "
        "WHERE i.source_id IS NOT NULL ORDER BY i.id").fetchall()
    half = size // 2
    picked = rng.sample(agent, min(half, len(agent))) + rng.sample(legacy, min(size - half, len(legacy)))
    return [{
        "institute_id": r["id"],
        "stratum": "agent_researched" if r["source_id"] else "legacy",
        "name": r["name"], "city": r["city"], "state": r["state"],
        "website": r["website"], "institution_type": r["institution_type"],
        "group_code": r["group_code"], "family_slug": r["family_slug"],
        "evidence_url": r["institution_type_source_url"] or r["class_source"] or r["website"] or "",
    } for r in picked]


def course_rows(con: sqlite3.Connection, size: int, rng: random.Random) -> list[dict]:
    family = con.execute(
        "SELECT c.*, i.name AS institute FROM institute_courses c JOIN institutes i ON i.id = c.institute_id "
        "WHERE c.verification_status LIKE 'verified_programme_family%' ORDER BY c.id").fetchall()
    other = con.execute(
        "SELECT c.*, i.name AS institute FROM institute_courses c JOIN institutes i ON i.id = c.institute_id "
        "WHERE c.verification_status NOT LIKE 'verified_programme_family%' ORDER BY c.id").fetchall()
    take_family = min(len(family), max(20, round(size * len(family) / max(1, len(family) + len(other)))))
    picked = rng.sample(family, take_family) + rng.sample(other, min(size - take_family, len(other)))
    return [{
        "course_id": r["id"], "stratum": r["verification_status"], "institute": r["institute"],
        "course": r["name"], "level": r["level"], "specialization": r["specialization"],
        "duration": r["duration"], "mode": r["mode"], "eligibility": r["eligibility"],
        "evidence_url": r["official_course_url"],
    } for r in picked]


def link_rows(con: sqlite3.Connection, size: int, rng: random.Random) -> list[dict]:
    links = con.execute(
        "SELECT l.node_id, l.institute_id, n.name AS node, i.name AS institute, i.city, i.state "
        "FROM node_institutes l JOIN career_nodes n ON n.id = l.node_id "
        "JOIN institutes i ON i.id = l.institute_id ORDER BY l.node_id, l.institute_id").fetchall()
    return [{
        "node_id": r["node_id"], "institute_id": r["institute_id"], "stratum": "all_links",
        "career_path": r["node"], "institute": r["institute"], "city": r["city"], "state": r["state"],
    } for r in rng.sample(links, min(size, len(links)))]


def write_sheet(path: Path, rows: list[dict], verdict_columns: tuple[str, ...]) -> None:
    fields = list(rows[0]) + list(verdict_columns) + list(REVIEW_COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, **{c: "" for c in verdict_columns + REVIEW_COLUMNS}})


def sample(database: Path, out_dir: Path, size: int) -> None:
    rng = random.Random(SEED)
    con = connect_readonly(database)
    try:
        builders = {"institutes": institute_rows, "courses": course_rows, "links": link_rows}
        for name, build in builders.items():
            rows = build(con, size, rng)
            write_sheet(out_dir / f"{name}.csv", rows, SHEETS[name])
            print(f"wrote {len(rows)} rows to {out_dir / (name + '.csv')}")
    finally:
        con.close()


def score_sheet(path: Path, columns: tuple[str, ...]) -> list[str]:
    """Report lines for one filled sheet; raises ValueError on an unknown verdict."""
    lines: list[str] = []
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for column in columns:
        buckets: dict[str, dict[str, int]] = {}
        for row in rows:
            verdict = (row.get(column) or "").strip().lower()
            if not verdict:
                continue
            if verdict not in VERDICTS:
                raise ValueError(f"{path.name} row {row.get('institute_id') or row.get('course_id') or row.get('node_id')}: "
                                 f"'{verdict}' is not one of {VERDICTS}")
            for key in ("ALL", row.get("stratum", "")):
                bucket = buckets.setdefault(key, {v: 0 for v in VERDICTS})
                bucket[verdict] += 1
        if not buckets:
            lines.append(f"{path.stem}.{column}: not filled in yet ({len(rows)} rows)")
            continue
        for key, counts in sorted(buckets.items()):
            decided = counts["correct"] + counts["incorrect"]
            low, high = wilson(counts["correct"], decided)
            precision = f"{counts['correct'] / decided:.3f}" if decided else "n/a"
            lines.append(f"{path.stem}.{column} [{key}]: precision {precision} "
                         f"(95% CI {low:.3f}-{high:.3f}) from {decided} checked; "
                         f"{counts['cannot_check']} cannot_check")
    return lines


def score(directory: Path) -> int:
    status = 0
    for name, columns in SHEETS.items():
        path = directory / f"{name}.csv"
        if not path.exists():
            print(f"missing {path}")
            status = 1
            continue
        try:
            print("\n".join(score_sheet(path, columns)))
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            status = 1
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    drawing = commands.add_parser("sample", help="write blank review sheets")
    drawing.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    drawing.add_argument("--out-dir", type=Path, default=DEFAULT_DIR)
    drawing.add_argument("--size", type=int, default=100)
    scoring = commands.add_parser("score", help="score filled review sheets")
    scoring.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    args = parser.parse_args(argv)
    if args.command == "sample":
        sample(args.database, args.out_dir, args.size)
        return 0
    return score(args.dir)


if __name__ == "__main__":
    raise SystemExit(main())
