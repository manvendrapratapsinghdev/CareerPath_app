#!/usr/bin/env python3
"""Load one institution batch (e.g. "A1: IITs and IISc") into the database.

A batch spec (research/batches/<batch>.json) lists the institutes of one or
more families taken from an official government list. For every institute
the loader:

1. finds its existing rows by name and merges duplicates into one row,
   moving every link (career nodes, courses, categories, rankings ...);
2. inserts it if it is new, and sets its official name, city, state and
   website (city and state come from NIRF unless the spec gives them);
3. records its group, family and ownership (institute_classification) and
   the official list it was verified against (institute_verifications);
4. upserts optional campus links only when the spec names a seeded canonical
   place and supplies a source URL; it never derives a district from a city;
5. upserts optional source-backed NAAC/NBA accreditation records;
6. replaces its NIRF rankings for the snapshot year with every category it
   appears in;
7. links it to the batch's career nodes;
8. attaches department/centre rows to it as children, merging duplicates
   (a campus marked "new" is inserted when no row has its name);
9. marks national summary rows ("IITs") as family records;
10. rebuilds every institute's domain tiers (tooling/domain_tiers.py).

Nothing is written when any institute fails a check (no NIRF match, a
department that does not exist, ...). Run with --dry-run to see the report.

Usage: python3 tooling/load_family_batch.py research/batches/A1_iit_iisc.json \
           [--database path] [--dry-run]
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from domain_tiers import assign_tiers

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"

GOVERNMENT_OWNERSHIP = {"central_govt", "state_govt", "govt_aided", "ppp"}
# Ownership of a statutory professional body (G10a), stored as NULL.
NOT_APPLICABLE = "not_applicable"


class BatchError(Exception):
    """The batch cannot be loaded as written."""


class Claims:
    """Institute rows and names already taken by this batch."""

    def __init__(self) -> None:
        self.ids: set[int] = set()
        self.names: set[str] = set()


def is_http_url(value: Any) -> bool:
    """Require a syntactically valid HTTP(S) URL; source authority is reviewed separately."""
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value.strip())
        # Accessing port also validates that an explicit port is numeric/in range.
        _ = parsed.port
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def normalize(name: str) -> str:
    folded = name.casefold().replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", folded).split())


def institute_references(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    """Every (table, column) whose foreign key points at institutes(id)."""
    tables = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    references = []
    for table in tables:
        for key in connection.execute(f"PRAGMA foreign_key_list({table})"):
            if key[2] == "institutes":
                references.append((table, key[3]))
    return references


def merge_into(connection: sqlite3.Connection, keep: int, drop: int) -> None:
    """Move every link of institute [drop] to [keep], then delete [drop].

    The kept row also takes [drop]'s source id, website and description when
    it has none, so a later re-import still finds it by source id. Two rows
    that both have a source id are never merged: the research importer looks
    rows up by it and would bring the dropped one back."""
    if keep == drop:
        raise BatchError(f"cannot merge institute {keep} into itself")
    source_id, website, description = connection.execute(
        "SELECT source_id, website, description FROM institutes WHERE id = ?", (drop,)
    ).fetchone()
    kept_source_id = connection.execute(
        "SELECT source_id FROM institutes WHERE id = ?", (keep,)
    ).fetchone()[0]
    if source_id is not None and kept_source_id is not None and source_id != kept_source_id:
        raise BatchError(
            f"institutes {keep} and {drop} both have a research source_id; not merging them"
        )
    for table, column in institute_references(connection):
        connection.execute(
            f"UPDATE OR IGNORE {table} SET {column} = ? WHERE {column} = ?", (keep, drop)
        )
        connection.execute(f"DELETE FROM {table} WHERE {column} = ?", (drop,))
    connection.execute("DELETE FROM institutes WHERE id = ?", (drop,))
    connection.execute(
        "UPDATE institutes SET source_id = COALESCE(source_id, ?), "
        "website = COALESCE(website, ?), description = COALESCE(description, ?) WHERE id = ?",
        (source_id, website, description, keep),
    )


def near_matches(connection: sqlite3.Connection, institute_id: int) -> list[int]:
    """Other institutes in the same city whose name is almost the same.

    Brackets, the city and small words are ignored, so "Law School (ABC)" and
    "Law School, Pune" match. Family summaries and departments are left out."""
    def key(name: str, city: str | None) -> str:
        words = normalize(re.sub(r"\([^)]*\)", " ", name)).split()
        ignored = {"the", "of", "and", "in", *normalize(city or "").split()}
        return " ".join(word for word in words if word not in ignored)

    name, city = connection.execute(
        "SELECT name, city FROM institutes WHERE id = ?", (institute_id,)
    ).fetchone()
    wanted = key(name, city)
    return [
        row_id
        for row_id, other, other_city in connection.execute(
            "SELECT i.id, i.name, i.city FROM institutes i "
            "LEFT JOIN institute_classification k ON k.institute_id = i.id "
            "WHERE i.id <> ? AND lower(ifnull(i.city, '')) = lower(ifnull(?, '')) "
            "AND ifnull(k.is_family_record, 0) = 0 AND k.parent_institute_id IS NULL "
            "ORDER BY i.id",
            (institute_id, city),
        )
        if difflib.SequenceMatcher(None, wanted, key(other, other_city), autojunk=False).ratio() >= 0.93
    ]


def warn_near_matches(connection: sqlite3.Connection, institute_id: int) -> None:
    """Tell the person running an import that a new row may be a duplicate."""
    matches = near_matches(connection, institute_id)
    if matches:
        print(
            f"WARNING: new institute {institute_id} may be the same as {matches}; "
            "check, then add the pair to merge_duplicate_institutes.py",
            file=sys.stderr,
        )


def link_count(connection: sqlite3.Connection, institute_id: int) -> int:
    return sum(
        connection.execute(
            f"SELECT COUNT(*) FROM {table} WHERE institute_id = ?", (institute_id,)
        ).fetchone()[0]
        for table in ("node_institutes", "institute_courses", "institute_categories",
                      "institute_rankings")
    )


def find_rows(connection: sqlite3.Connection, names: list[str]) -> list[int]:
    wanted = {normalize(name) for name in names}
    return [
        row_id
        for row_id, name in connection.execute("SELECT id, name FROM institutes ORDER BY id")
        if normalize(name) in wanted
    ]


def consolidate(
    connection: sqlite3.Connection,
    name: str,
    existing: list[str],
    report: dict[str, Any],
    claimed: Claims,
) -> int | None:
    """Merge the rows named [existing] (and [name]) into one; return its id.

    A row or name already claimed by another institute or department of this
    batch is never merged away: overlapping names are an error in the spec."""
    names = {normalize(n) for n in [name, *existing]}
    ids = find_rows(connection, [name, *existing])
    taken = sorted(names & claimed.names) or [
        _name_of(connection, i) for i in ids if i in claimed.ids
    ]
    if taken:
        raise BatchError(f"{name}: '{taken[0]}' already belongs to another institute in this batch")
    claimed.names |= names
    if not ids:
        return None
    exact = [i for i in ids if normalize(_name_of(connection, i)) == normalize(name)]
    keep = exact[0] if exact else max(ids, key=lambda i: (link_count(connection, i), -i))
    for drop in ids:
        if drop != keep:
            report["merged"].append(f"{_name_of(connection, drop)} -> {name}")
            merge_into(connection, keep, drop)
    return keep


def _name_of(connection: sqlite3.Connection, institute_id: int) -> str:
    return connection.execute(
        "SELECT name FROM institutes WHERE id = ?", (institute_id,)
    ).fetchone()[0]


def nirf_entries(
    snapshot: dict[str, Any], names: list[str], city: str | None = None
) -> list[dict[str, Any]]:
    """NIRF entries for one institute. Several campuses can share a name
    (Amity University), so a name found in more than one city needs [city]."""
    wanted = {normalize(name) for name in names}
    entries = [entry for entry in snapshot["entries"] if normalize(entry["name"]) in wanted]
    if city is not None:
        entries = [entry for entry in entries if normalize(entry["city"]) == normalize(city)]
    else:
        cities = {normalize(entry["city"]) for entry in entries}
        if len(cities) > 1:
            raise BatchError(f"{names[0]}: NIRF lists it in {len(cities)} cities; set nirf_city")
    categories = [entry["category"] for entry in entries]
    if len(categories) != len(set(categories)):
        raise BatchError(f"{names[0]}: more than one NIRF entry in the same category")
    return entries


def node_ids(connection: sqlite3.Connection, slugs: list[str]) -> list[int]:
    ids = []
    for slug in slugs:
        row = connection.execute("SELECT id FROM career_nodes WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            raise BatchError(f"unknown career node slug: {slug}")
        ids.append(row[0])
    return ids


def describe(item: dict[str, Any], family_name: str, entries: list[dict[str, Any]],
             year: int, list_name: str, group_name: str, single: bool) -> str:
    """A short description built only from verified fields. A family with
    one member (NISER) is not "one of" itself, so it names the group."""
    if single:
        text = f"{item['name']} — {group_name}. Verified against {list_name}."
    else:
        text = f"{item['name']} is one of the {family_name}, listed in {list_name}."
    ranked = sorted(
        (e for e in entries if e["rank"] is not None), key=lambda e: e["rank"]
    )
    if ranked:
        best = ranked[0]
        text += f" NIRF {year}: rank {best['rank']} in {best['category']}."
    elif entries:
        text += f" NIRF {year}: band {entries[0]['rank_band']} in {entries[0]['category']}."
    return text


def relocate(connection: sqlite3.Connection, institute_id: int, city: str, state: str) -> None:
    """Set the official city and state. A district is never guessed, so one
    recorded for a different city or state is cleared."""
    old_city, old_state = connection.execute(
        "SELECT city, state FROM institutes WHERE id = ?", (institute_id,)
    ).fetchone()
    unchanged = (normalize(old_city or ""), normalize(old_state or "")) == (
        normalize(city), normalize(state))
    connection.execute(
        "UPDATE institutes SET city = ?, state = ?, "
        "district = CASE WHEN ? THEN district ELSE NULL END WHERE id = ?",
        (city, state, unchanged, institute_id),
    )


def campus_place(connection: sqlite3.Connection, campus: dict[str, Any]) -> tuple[int, str, str]:
    """Return the canonical city and state for an explicitly referenced place."""
    place_id = campus.get("place_id")
    if type(place_id) is not int:
        raise BatchError(f"campus place_id must be an integer: {campus.get('name', '<unnamed>')}")
    row = connection.execute(
        "SELECT p.name, s.name FROM places p "
        "JOIN districts d ON d.lgd_code = p.district_lgd "
        "JOIN states s ON s.code = d.state_code WHERE p.id = ?",
        (place_id,),
    ).fetchone()
    if row is None:
        raise BatchError(f"campus place_id {place_id} is not a seeded canonical place")
    return place_id, row[0], row[1]


def add_campuses(
    connection: sqlite3.Connection,
    institute_id: int,
    campuses: list[dict[str, Any]],
    verified_at: str,
    report: dict[str, Any],
) -> None:
    """Upsert only campuses tied to an existing canonical place and source."""
    if not isinstance(campuses, list):
        raise BatchError("campuses must be a list")
    if any(not isinstance(campus, dict) for campus in campuses):
        raise BatchError(f"institute {institute_id}: campus entries must be objects")
    seen: set[tuple[int, str]] = set()
    main_place_ids = [c.get("place_id") for c in campuses if c.get("is_main") is True]
    if len(main_place_ids) > 1:
        raise BatchError(f"institute {institute_id}: more than one main campus")

    for campus in campuses:
        name = campus.get("name")
        if name is not None and (not isinstance(name, str) or not name.strip()):
            raise BatchError(f"institute {institute_id}: campus name must be non-empty text or null")
        if isinstance(name, str):
            name = name.strip()
        source_url = campus.get("source_url")
        if isinstance(source_url, str):
            source_url = source_url.strip()
        if not is_http_url(source_url):
            raise BatchError(f"institute {institute_id}: campus needs a valid HTTP(S) source_url")
        if not isinstance(campus.get("is_main", False), bool):
            raise BatchError(f"institute {institute_id}: campus is_main must be boolean")

        place_id, _, _ = campus_place(connection, campus)
        key = (place_id, normalize(name or ""))
        if key in seen:
            raise BatchError(f"institute {institute_id}: duplicate campus entry for place {place_id}")
        seen.add(key)

        existing_rows = connection.execute(
            "SELECT id, place_id, name FROM campuses WHERE institute_id = ? "
            "AND place_id = ? ORDER BY id",
            (institute_id, place_id),
        ).fetchall()
        existing = next(
            (row for row in existing_rows if normalize(row[2] or "") == normalize(name or "")),
            None,
        )
        is_main = int(campus.get("is_main", False))
        if is_main:
            current_mains = connection.execute(
                "SELECT id, place_id FROM campuses WHERE institute_id = ? AND is_main = 1 "
                "ORDER BY id",
                (institute_id,),
            ).fetchall()
            if len(current_mains) > 1:
                raise BatchError(f"institute {institute_id}: multiple existing main campuses")
            current_main = current_mains[0] if current_mains else None
            if current_main is not None and current_main[1] != place_id:
                raise BatchError(
                    f"institute {institute_id}: new main campus conflicts with existing campus {current_main[0]}"
                )
            if existing is None and current_main is not None:
                existing = connection.execute(
                    "SELECT id, place_id, name FROM campuses WHERE id = ?", (current_main[0],)
                ).fetchone()
            elif current_main is not None and existing[0] != current_main[0]:
                connection.execute("UPDATE campuses SET is_main = 0 WHERE id = ?", (current_main[0],))

        if existing is None:
            connection.execute(
                "INSERT INTO campuses (institute_id, name, place_id, is_main, source_url, verified_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (institute_id, name, place_id, is_main, source_url, verified_at),
            )
            report["campuses_added"].append(name or str(place_id))
        else:
            connection.execute(
                "UPDATE campuses SET name = ?, is_main = ?, source_url = ?, verified_at = ? WHERE id = ?",
                (name, is_main, source_url, verified_at, existing[0]),
            )
            report["campuses_updated"].append(name or str(place_id))


def add_accreditations(
    connection: sqlite3.Connection,
    institute_id: int,
    accreditations: list[dict[str, Any]],
    report: dict[str, Any],
) -> None:
    """Upsert source-backed NAAC/NBA records without deriving accreditation status."""
    if not isinstance(accreditations, list):
        raise BatchError("accreditations must be a list")
    seen: set[tuple[str, str]] = set()
    for item in accreditations:
        if not isinstance(item, dict):
            raise BatchError(f"institute {institute_id}: accreditation entries must be objects")
        body = item.get("body")
        if not isinstance(body, str) or body not in {"NAAC", "NBA"}:
            raise BatchError(f"institute {institute_id}: unsupported accreditation body {body!r}")
        programme = item.get("programme", "")
        if not isinstance(programme, str):
            raise BatchError(f"institute {institute_id}: accreditation programme must be text")
        programme = programme.strip()
        for field in ("grade", "status"):
            if item.get(field) is not None and not isinstance(item[field], str):
                raise BatchError(f"institute {institute_id}: accreditation {field} must be text or null")
        source_url = item.get("source_url")
        if isinstance(source_url, str):
            source_url = source_url.strip()
        if not is_http_url(source_url):
            raise BatchError(f"institute {institute_id}: accreditation needs a valid HTTP(S) source_url")
        if body == "NBA" and not programme:
            raise BatchError(f"institute {institute_id}: NBA accreditation needs a programme")
        if not any(isinstance(item.get(field), str) and item[field].strip() for field in ("grade", "status")):
            raise BatchError(f"institute {institute_id}: accreditation needs a grade or status")
        valid_until = item.get("valid_until")
        if valid_until is not None:
            try:
                date.fromisoformat(valid_until)
            except (TypeError, ValueError) as error:
                raise BatchError(
                    f"institute {institute_id}: invalid accreditation valid_until date {valid_until!r}"
                ) from error
        key = (body, programme)
        if key in seen:
            raise BatchError(f"institute {institute_id}: duplicate {body} accreditation for {programme!r}")
        seen.add(key)
        connection.execute(
            "INSERT OR REPLACE INTO institute_accreditations "
            "(institute_id, body, programme, grade, status, valid_until, source_url) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (institute_id, body, programme, item.get("grade"), item.get("status"),
             valid_until, source_url),
        )
        report["accreditations"] += 1


def classify(
    connection: sqlite3.Connection,
    institute_id: int,
    spec: dict[str, Any],
    *,
    parent_id: int | None = None,
    family_record: bool = False,
    confidence: str = "high",
) -> None:
    ownership = spec.get("ownership")
    if ownership is None:
        raise BatchError(f"{spec['name']}: no ownership given")
    ugc = spec.get("ugc")
    if ownership == NOT_APPLICABLE:
        # A statutory professional body (ICAI) is neither government nor
        # private; it is stored with no ownership and no UGC check.
        if spec["group"] != "G10a":
            raise BatchError(
                f"{spec['name']}: ownership '{NOT_APPLICABLE}' is only for G10a professional bodies"
            )
        if ugc is not None:
            raise BatchError(f"{spec['name']}: UGC check is for private institutions only")
        ownership = None
    elif ownership in GOVERNMENT_OWNERSHIP and ugc is not None:
        raise BatchError(f"{spec['name']}: UGC check is for private institutions only")
    elif ownership not in GOVERNMENT_OWNERSHIP and ugc is None:
        raise BatchError(f"{spec['name']}: private institutions need a UGC Yes/No check")
    connection.execute(
        "INSERT OR REPLACE INTO institute_classification (institute_id, group_code, "
        "family_slug, ownership, statutory_basis, admits_students, parent_institute_id, "
        "is_family_record, regulators, listed, ugc_verified, ugc_list_name, "
        "ugc_reference_id, ugc_source_url, ugc_checked_at, confidence, source_url, "
        "verified_at, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            institute_id, spec["group"], spec["family"], ownership,
            spec.get("statutory_basis"),
            # An institute still being built is listed but marked as not admitting.
            int(spec.get("admits_students", True)),
            parent_id, int(family_record),
            spec.get("regulators"),
            None if ugc is None else int(ugc["verified"]),
            None if ugc is None else ugc.get("list_name"),
            None if ugc is None else ugc.get("reference_id"),
            None if ugc is None else ugc.get("source_url"),
            None if ugc is None else spec["verified_at"],
            confidence, spec["verification"]["list_url"], spec["verified_at"],
            spec.get("notes"),
        ),
    )


def load(connection: sqlite3.Connection, batch: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
    year = snapshot["metadata"]["year"]
    report: dict[str, Any] = {
        "batch": batch["batch"], "inserted": [], "updated": [], "renamed": [], "merged": [],
        "departments": [], "summary_rows": [], "rankings": 0, "node_links": 0,
        "campuses_added": [], "campuses_updated": [], "accreditations": 0,
    }
    family_names = dict(connection.execute("SELECT slug, name FROM families"))
    group_names = dict(connection.execute("SELECT code, name FROM institution_groups"))
    defaults = batch.get("defaults", {})
    claimed = Claims()

    for raw in batch["institutes"]:
        item = {**defaults, **raw, "verified_at": batch["verified_at"]}
        item["verification"] = {**batch["verification"], **raw.get("verification", {})}
        if item["family"] not in family_names:
            raise BatchError(f"{item['name']}: unknown family {item['family']}")
        entries = nirf_entries(
            snapshot, item.get("nirf_names", [item["name"]]), item.get("nirf_city")
        )
        if not entries and item.get("nirf", True):
            raise BatchError(f"{item['name']}: no NIRF {year} entry matches")
        located = next((e for e in entries if e["nirf_institute_id"]), entries[0] if entries else None)
        campus_specs = item.get("campuses", [])
        if not isinstance(campus_specs, list) or any(not isinstance(c, dict) for c in campus_specs):
            raise BatchError(f"{item['name']}: campuses must be a list of objects")
        main_campuses = [c for c in campus_specs if c.get("is_main") is True]
        if len(main_campuses) > 1:
            raise BatchError(f"{item['name']}: more than one main campus")
        main_place = campus_place(connection, main_campuses[0]) if main_campuses else None
        campus_city = main_place[1] if main_place else None
        campus_state = main_place[2] if main_place else None
        city = item.get("city") or (located or {}).get("city") or campus_city
        state = item.get("state") or (located or {}).get("state") or campus_state
        if not city or not state:
            raise BatchError(f"{item['name']}: no city/state")
        if main_place and (
            normalize(city) != normalize(main_place[1]) or normalize(state) != normalize(main_place[2])
        ):
            raise BatchError(
                f"{item['name']}: main campus place {main_place[1]}, {main_place[2]} "
                f"does not match institute location {city}, {state}"
            )

        institute_id = consolidate(
            connection, item["name"], item.get("existing", []), report, claimed
        )
        if institute_id is None:
            connection.execute(
                # source_id stays NULL: it marks rows from the state research
                # imports; a batch row is traced by its verification record.
                "INSERT INTO institutes (name, city, state, website, description, "
                "institution_type) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    item["name"], city, state, item.get("website"),
                    describe(item, family_names[item["family"]], entries, year,
                             item["verification"]["list_name"], group_names[item["group"]],
                             batch.get("families", {}).get(item["family"], {})
                             .get("national_count") == 1),
                    item.get("legacy_type"),
                ),
            )
            institute_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
            report["inserted"].append(item["name"])
        else:
            old_name = _name_of(connection, institute_id)
            if old_name != item["name"]:
                # Short names disappear from the data; add search aliases for them.
                report["renamed"].append(f"{old_name} -> {item['name']}")
            relocate(connection, institute_id, city, state)
            connection.execute(
                "UPDATE institutes SET name = ?, website = COALESCE(?, website), "
                "institution_type = COALESCE(?, institution_type) WHERE id = ?",
                # An unknown website is never guessed; a known one is kept.
                (item["name"], item.get("website"), item.get("legacy_type"), institute_id),
            )
            report["updated"].append(item["name"])
        connection.execute(
            "UPDATE institutes SET institution_type_source_url = ?, "
            "institution_type_confidence = 'high', institution_type_verified_at = ?, "
            "institution_type_notes = ? WHERE id = ?",
            (item["verification"]["list_url"], batch["verified_at"],
             f"Verified against {item['verification']['list_name']} (batch {batch['batch']}).",
             institute_id),
        )
        if item.get("description"):
            # An earlier description that no longer fits (a renamed university) is replaced.
            connection.execute(
                "UPDATE institutes SET description = ? WHERE id = ?", (item["description"], institute_id)
            )
        claimed.ids.add(institute_id)

        add_campuses(connection, institute_id, campus_specs, batch["verified_at"], report)
        add_accreditations(
            connection, institute_id, item.get("accreditations", []), report
        )

        # A status that rests on an old or partial source is not "high".
        classify(connection, institute_id, item, confidence=item.get("confidence", "high"))
        verification = item["verification"]
        connection.execute(
            "INSERT OR REPLACE INTO institute_verifications (institute_id, authority, "
            "list_name, list_url, list_as_of, reference_id, verified_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (institute_id, verification["authority"], verification["list_name"],
             verification["list_url"], verification.get("list_as_of"),
             item.get("reference_id"), batch["verified_at"]),
        )

        connection.execute(
            "DELETE FROM institute_rankings WHERE institute_id = ? AND system = 'NIRF' AND year = ?",
            (institute_id, year),
        )
        for entry in entries:
            connection.execute(
                "INSERT INTO institute_rankings (institute_id, system, year, category, "
                "nirf_institute_id, rank, rank_band, score, source_url) "
                "VALUES (?, 'NIRF', ?, ?, ?, ?, ?, ?, ?)",
                (institute_id, year, entry["category"], entry["nirf_institute_id"],
                 entry["rank"], entry["rank_band"], entry["score"], entry["source_url"]),
            )
            report["rankings"] += 1

        for node_id in node_ids(connection, item.get("nodes", [])):
            cursor = connection.execute(
                "INSERT OR IGNORE INTO node_institutes (node_id, institute_id) VALUES (?, ?)",
                (node_id, institute_id),
            )
            report["node_links"] += cursor.rowcount

        for department in item.get("departments", []):
            if isinstance(department, str):
                department = {"name": department}
            department_id = consolidate(
                connection, department["name"], department.get("existing", []), report, claimed
            )
            if department_id is None and department.get("new"):
                # A campus from the official list that the data never had (IMU Kochi).
                connection.execute(
                    "INSERT INTO institutes (name, city, state, website, description, "
                    "institution_type) VALUES (?, ?, ?, ?, ?, ?)",
                    (department["name"], department.get("city", city),
                     department.get("state", state), item.get("website"),
                     f"{department['name']} is a campus of {item['name']}, listed in "
                     f"{item['verification']['list_name']}.",
                     item.get("legacy_type")),
                )
                department_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
                report["inserted"].append(department["name"])
            elif department_id is None:
                raise BatchError(f"{item['name']}: department not found: {department['name']}")
            # A department at another campus (IIM Lucknow's Noida campus) keeps its place.
            relocate(connection, department_id, department.get("city", city),
                     department.get("state", state))
            # Departments come from earlier curated research, not the official list.
            classify(connection, department_id,
                     {**item, "name": department["name"], "notes": department.get("notes")},
                     parent_id=institute_id, confidence="medium")
            claimed.ids.add(department_id)
            report["departments"].append(f"{department['name']} -> {item['name']}")

    for summary in batch.get("summary_rows", []):
        ids = find_rows(connection, [summary["name"]])
        if not ids:
            raise BatchError(f"summary row not found: {summary['name']}")
        if ids[0] in claimed.ids or normalize(summary["name"]) in claimed.names:
            raise BatchError(f"summary row {summary['name']} is also a listed institute")
        spec = {**defaults, **summary, "verified_at": batch["verified_at"],
                "verification": batch["verification"]}
        classify(connection, ids[0], spec, family_record=True)
        report["summary_rows"].append(summary["name"])

    for slug, family in batch.get("families", {}).items():
        connection.execute(
            "UPDATE families SET national_count = ?, national_count_as_of = ?, "
            "official_list_url = ? WHERE slug = ?",
            (family["national_count"], family["as_of"], family["official_list_url"], slug),
        )
        listed = connection.execute(
            "SELECT COUNT(*) FROM institute_classification WHERE family_slug = ? "
            "AND parent_institute_id IS NULL AND is_family_record = 0",
            (slug,),
        ).fetchone()[0]
        if listed != family["national_count"]:
            raise BatchError(
                f"family {slug}: {listed} institutes loaded, official count is "
                f"{family['national_count']}"
            )
    # Tiers follow from groups and career links, so they are rebuilt with every batch.
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'domain_tiers'"
    ).fetchone():
        report["tiers"] = assign_tiers(connection)
    problems = connection.execute("PRAGMA foreign_key_check").fetchall()
    if problems:
        raise BatchError(f"foreign key problems: {problems[:5]}")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("batch", type=Path)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    batch = json.loads(args.batch.read_text(encoding="utf-8"))
    snapshot = json.loads((REPO_ROOT / batch["nirf_snapshot"]).read_text(encoding="utf-8"))
    connection = sqlite3.connect(args.database)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.execute("BEGIN")
        report = load(connection, batch, snapshot)
        if args.dry_run:
            connection.rollback()
        else:
            connection.commit()
    except (BatchError, sqlite3.Error) as error:
        connection.rollback()
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    finally:
        connection.close()
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print("(dry run: nothing written)" if args.dry_run else "written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
