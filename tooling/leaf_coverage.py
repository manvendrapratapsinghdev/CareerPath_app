#!/usr/bin/env python3
"""Is "every leaf has books, institutes and job sectors" real coverage or filler?

All 275 leaf career nodes link to at least one book, institute and job sector.
That is either thorough curation or template filling. This read-only report
shows how the links are spread, how many leaves share an identical resource
list, and how the 6,204 node-to-institute links (which carry no source or
confidence column) split by how the institute itself was sourced.

Usage:
  python3 tooling/leaf_coverage.py [--database path]
"""

from __future__ import annotations

import argparse
import sqlite3
import statistics
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"

RESOURCES = {
    "books": ("node_books", "book_id"),
    "institutes": ("node_institutes", "institute_id"),
    "job sectors": ("node_job_sectors", "job_sector_id"),
}


def connect_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def leaf_ids(con: sqlite3.Connection) -> list[int]:
    return [r[0] for r in con.execute(
        "SELECT id FROM career_nodes WHERE id NOT IN "
        "(SELECT parent_id FROM career_nodes WHERE parent_id IS NOT NULL)")]


def resource_sets(con: sqlite3.Connection, table: str, column: str, leaves: list[int]) -> dict[int, frozenset]:
    sets: dict[int, set] = {leaf: set() for leaf in leaves}
    for node, item in con.execute(f"SELECT node_id, {column} FROM {table}"):
        if node in sets:
            sets[node].add(item)
    return {k: frozenset(v) for k, v in sets.items()}


def report(con: sqlite3.Connection) -> str:
    leaves = leaf_ids(con)
    lines = [f"# Leaf coverage ({len(leaves)} leaf nodes)", ""]
    lines.append("| Resource | leaves with ≥1 | median per leaf | max | distinct lists | "
                 "leaves sharing a list with another leaf | largest group sharing one list |")
    lines.append("|---|---|---|---|---|---|---|")
    for label, (table, column) in RESOURCES.items():
        sets = resource_sets(con, table, column, leaves)
        sizes = [len(s) for s in sets.values()]
        groups = Counter(sets.values())
        shared = sum(count for count in groups.values() if count > 1)
        lines.append(f"| {label} | {sum(1 for n in sizes if n)} | {statistics.median(sizes):g} | "
                     f"{max(sizes)} | {len(groups)} | {shared} | {max(groups.values())} |")

    total_links = con.execute("SELECT COUNT(*) FROM node_institutes").fetchone()[0]
    split = con.execute(
        "SELECT CASE WHEN i.source_id IS NOT NULL THEN 'institute researched by agents' "
        "WHEN c.institute_id IS NOT NULL THEN 'legacy institute, later classified' "
        "ELSE 'legacy institute, not classified' END AS kind, COUNT(*) "
        "FROM node_institutes l JOIN institutes i ON i.id = l.institute_id "
        "LEFT JOIN institute_classification c ON c.institute_id = i.id GROUP BY kind ORDER BY 2 DESC").fetchall()
    lines += ["", f"## Node-to-institute links ({total_links}); no source or confidence column exists", "",
              "| Institute's own provenance | links |", "|---|---|"]
    lines += [f"| {kind} | {count} |" for kind, count in split]
    top = con.execute(
        "SELECT i.name, COUNT(*) c FROM node_institutes l JOIN institutes i ON i.id = l.institute_id "
        "GROUP BY l.institute_id ORDER BY c DESC LIMIT 5").fetchall()
    lines += ["", "Most-linked institutes (a broad link pattern suggests generic filler): " +
              "; ".join(f"{name} ({count})" for name, count in top)]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args(argv)
    con = connect_readonly(args.database)
    try:
        print(report(con))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
