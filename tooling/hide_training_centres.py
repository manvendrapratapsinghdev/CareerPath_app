#!/usr/bin/env python3
"""Hide the coaching and training centres from career lists and ladders.

The research classified 42 institutes as G10b (private training and coaching).
The owner chose on 2026-12-24 to hide them, except the four in SHOWN, where
students can study a full programme. One was already hidden.

Each gets a classification row with listed = 0. Its ownership stays empty: the
table accepts "private" only with a UGC Yes/No value, and these are not UGC
institutions. To show one again, delete its row and add its id to SHOWN.

Usage: python3 tooling/hide_training_centres.py [--database path] [--write]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from import_verified_legacy_classifications import DEFAULT_SOURCE, load_records
from load_family_batch import DEFAULT_DATABASE, BatchError

CHECKED_AT = "2026-12-24"
SHOWN = {
    97,  # Bombay Stock Exchange (BSE) Institute
    155,  # INIFD
    283,  # ITC Sangeet Research Academy
    284,  # KM Music Conservatory
}


def hide(connection: sqlite3.Connection, records: list[dict]) -> list[int]:
    """Ids hidden now; the caller commits. A row that already has a class is left alone."""
    hidden = []
    for record in records:
        institute_id = record["database_id"]
        if record.get("group_code") != "G10b" or institute_id in SHOWN:
            continue
        row = connection.execute(
            "SELECT i.name, k.group_code, k.listed FROM institutes i "
            "LEFT JOIN institute_classification k ON k.institute_id = i.id WHERE i.id = ?",
            (institute_id,)).fetchone()
        if row is None or row[0] != record["name"]:
            raise BatchError(f"{institute_id}: expected {record['name']!r}, found {row and row[0]!r}")
        if row[1] is not None:
            if row[1:] != ("G10b", 0):
                raise BatchError(f"{institute_id}: already classified as {row[1]}, listed = {row[2]}")
            continue
        connection.execute(
            "INSERT INTO institute_classification (institute_id, group_code, family_slug, regulators, "
            "listed, confidence, source_url, verified_at, notes) VALUES (?, 'G10b', ?, ?, 0, ?, ?, ?, ?)",
            (institute_id, record["family_slug"], json.dumps(record["regulators"]), record["confidence"],
             record["source_url"], CHECKED_AT,
             f"Evidence: {record['evidence']}\nHidden from lists by the owner's decision of {CHECKED_AT}."))
        hidden.append(institute_id)
    return hidden


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--write", action="store_true", help="save the changes; default is a dry run")
    args = parser.parse_args(argv)
    connection = sqlite3.connect(args.database)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        hidden = hide(connection, load_records(args.source))
        if args.write:
            connection.commit()
    finally:
        connection.close()
    print(f"{'Hid' if args.write else 'Would hide'} {len(hidden)} institutes: {hidden}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
