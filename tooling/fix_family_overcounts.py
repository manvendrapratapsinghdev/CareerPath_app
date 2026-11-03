#!/usr/bin/env python3
"""Clear the audit's T4 findings: rows counted as family members that are not (plan T0.1).

T4 compares each family's listed top-level institutes with the national count
of its official list. Five rows were counted as members although they are not:

  attach   a department or constituent college was loaded as a top-level
           member of its parent's family (Delhi School of Economics is the
           Department of Economics of the University of Delhi; three Udaipur
           colleges belong to MPUAT). They keep their own classification and
           become children of the parent, like the departments that
           cleanup_institutes.py attaches.
  refamily a constituent school sits in a family it is not part of (the GGSIPU
           law school is not a state law university). It moves to the family
           of its parent; GGSIPU itself has no row to attach it to.

cleanup_institutes.py refuses rows that a batch has classified, and all five
are classified, so this script lists them explicitly. Each fix checks the row's
name first and is skipped when already applied, so a re-run changes nothing.
None of the five has a tier row of its own and their parents already have theirs,
so institute_domain_tiers is left alone. (That table is stale in general: a rebuild
with domain_tiers.assign_tiers gives about 1,170 rows, the shipped asset has 600.
Refreshing it changes which institutes the app lists on each ladder, so it is its
own change.)

Not handled here: Acharya Narendra Deva University of Agriculture and
Technology is in the database twice (ids 674 and 714, 102 courses each, two
research source ids). load_family_batch.merge_into refuses that merge and the
course sets need a manual comparison, so the agricultural family stays one over.

Usage:
  python3 tooling/fix_family_overcounts.py [--database path]            # dry run, rolled back
  python3 tooling/fix_family_overcounts.py [--database path] --write    # commit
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

from load_family_batch import DEFAULT_DATABASE, BatchError


@dataclass(frozen=True)
class Attach:
    """Make [child_id] a child of [parent_id]."""

    child_id: int
    child_name: str
    parent_id: int
    parent_name: str


@dataclass(frozen=True)
class Refamily:
    """Move [institute_id] into [family_slug], keeping its group."""

    institute_id: int
    name: str
    family_slug: str
    reason: str


FIXES: tuple[Attach | Refamily, ...] = (
    Attach(87, "Delhi School of Economics", 51, "University of Delhi"),
    Attach(508, "College of Community and Applied Sciences, MPUAT Udaipur",
           1036, "Maharana Pratap University of Agriculture and Technology"),
    Attach(509, "College of Dairy & Food Technology",
           1036, "Maharana Pratap University of Agriculture and Technology"),
    Attach(560, "Rajasthan College of Agriculture",
           1036, "Maharana Pratap University of Agriculture and Technology"),
    Refamily(393, "University School of Law and Legal Studies, GGSIPU", "state_university",
             "a school of GGSIPU, a state general university, not a state law university"),
)


def _name(connection: sqlite3.Connection, institute_id: int) -> str | None:
    row = connection.execute("SELECT name FROM institutes WHERE id = ?", (institute_id,)).fetchone()
    return None if row is None else row[0]


def _classification(connection: sqlite3.Connection, institute_id: int) -> tuple[Any, ...] | None:
    return connection.execute(
        "SELECT group_code, family_slug, parent_institute_id, is_family_record "
        "FROM institute_classification WHERE institute_id = ?", (institute_id,)
    ).fetchone()


def _append_note(connection: sqlite3.Connection, institute_id: int, note: str) -> None:
    connection.execute(
        "UPDATE institute_classification SET notes = "
        "CASE WHEN notes IS NULL OR notes = '' THEN ? ELSE notes || char(10) || ? END "
        "WHERE institute_id = ?", (note, note, institute_id))


def apply(connection: sqlite3.Connection, verified_at: str) -> dict[str, list[str]]:
    """Apply every fix that is still needed. Refused fixes are listed, nothing else changes."""
    report: dict[str, list[str]] = {"attached": [], "moved": [], "already_applied": [], "refused": []}
    for fix in FIXES:
        child_id = fix.child_id if isinstance(fix, Attach) else fix.institute_id
        expected = fix.child_name if isinstance(fix, Attach) else fix.name
        label = f"{child_id} '{expected}'"
        if _name(connection, child_id) != expected:
            report["refused"].append(f"{label}: no institute with this id and name")
            continue
        current = _classification(connection, child_id)
        if current is None:
            report["refused"].append(f"{label}: not classified")
            continue
        group, family, parent, is_record = current

        if isinstance(fix, Attach):
            if parent == fix.parent_id:
                report["already_applied"].append(label)
                continue
            if parent is not None or is_record:
                report["refused"].append(f"{label}: already a child of another institute or a family record")
                continue
            parent_row = _classification(connection, fix.parent_id)
            if _name(connection, fix.parent_id) != fix.parent_name or parent_row is None:
                report["refused"].append(
                    f"{label}: parent {fix.parent_id} '{fix.parent_name}' not found or not classified")
                continue
            if parent_row[2] is not None or parent_row[3]:
                report["refused"].append(f"{label}: the parent is itself a child or a family record")
                continue
            connection.execute(
                "UPDATE institute_classification SET parent_institute_id = ? WHERE institute_id = ?",
                (fix.parent_id, child_id))
            _append_note(connection, child_id,
                         f"Attached to {fix.parent_name} by tooling/fix_family_overcounts.py on {verified_at}.")
            report["attached"].append(f"{expected} -> {fix.parent_name}")
        else:
            if family == fix.family_slug:
                report["already_applied"].append(label)
                continue
            target = connection.execute(
                "SELECT group_code FROM families WHERE slug = ?", (fix.family_slug,)).fetchone()
            if target is None:
                report["refused"].append(f"{label}: unknown family '{fix.family_slug}'")
                continue
            if target[0] != group:
                report["refused"].append(
                    f"{label}: family '{fix.family_slug}' is in group {target[0]}, the row is in {group}")
                continue
            connection.execute(
                "UPDATE institute_classification SET family_slug = ? WHERE institute_id = ?",
                (fix.family_slug, child_id))
            _append_note(connection, child_id,
                         f"Moved from '{family}' to '{fix.family_slug}' ({fix.reason}) by "
                         f"tooling/fix_family_overcounts.py on {verified_at}.")
            report["moved"].append(f"{expected}: {family} -> {fix.family_slug}")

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
        report = apply(connection, args.verified_at)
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
