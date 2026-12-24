#!/usr/bin/env python3
"""Add the campus of institutes whose research already has a verified district.

The 2026-11 Delhi and Maharashtra import stored city and district text but no
campus rows. For each verified record whose institute has no campus, this adds
one with the page that states its address, and rewrites the institute's
district as the official LGD name ("West Delhi" -> "West"). A district that is
not in the LGD master stops the run.

Dry run by default. Usage: python3 tooling/import_campus_locations.py [--apply]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from import_india_state_research import add_campus_location, resolve_district

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = ROOT / "assets/data/career_path.db"
DEFAULT_SOURCE = ROOT / "research/state_data/state-import-20261108/verified-institutions.json"
OFFICIAL_DISTRICTS = {"mumbai city": "Mumbai"}


def official_district(name: str) -> str:
    name = name.strip()
    if name.endswith(" Delhi") and name != "New Delhi":
        name = name.removesuffix(" Delhi")
    return OFFICIAL_DISTRICTS.get(name.casefold(), name)


def address_page(record: dict) -> dict:
    """The source that states the address: a contact page first, then any page said to give it."""
    sources = record["verification_sources"]
    for words, field in ((("contact", "location", "address"), "type"),
                         (("address", "campus"), "supports")):
        for source in sources:
            # The UGC data feed is not a page a reader can open.
            if "Getuniversity_details" not in source["url"] and any(
                word in str(source[field]).casefold() for word in words
            ):
                return {"type": "address", "url": source["url"]}
    return {"type": "address", "url": record["official_website"]}


def add_campuses(connection: sqlite3.Connection, payload: dict) -> list[tuple[int, str, str, str]]:
    connection.row_factory = sqlite3.Row
    added = []
    for record in payload["institutions"]:
        if (record.get("record_status") != "verified"
                or not str(record.get("district_verification_status")).startswith("verified")):
            continue
        row = connection.execute(
            "SELECT id, city, state FROM institutes WHERE source_id = ? "
            "AND id NOT IN (SELECT institute_id FROM campuses)", (record["id"],)).fetchone()
        if row is None:
            continue
        district = official_district(record["district"])
        if resolve_district(connection, row["state"], district) is None:
            raise ValueError(f"{row['id']}: {district!r} is not an official district of {row['state']}")
        source = address_page(record)
        add_campus_location(
            connection, row["id"],
            {"discovery_record": {}, "verification": {"district": district, "verification_sources": [source]}},
            row["state"], row["city"], payload["metadata"]["updated_on"])
        connection.execute("UPDATE institutes SET district = ? WHERE id = ?", (district, row["id"]))
        added.append((row["id"], row["city"], district, source["url"]))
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
            added = add_campuses(connection, json.loads(args.source.read_text(encoding="utf-8")))
            for row in added:
                print(*row, sep=" | ")
            if not args.apply:
                connection.rollback()
        print(f"{len(added)} campuses {'added' if args.apply else 'to add (dry run)'}")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
