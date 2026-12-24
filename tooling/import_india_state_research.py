#!/usr/bin/env python3
"""Load the India state-research package into the app SQLite database.

All state candidates, course evidence, and website-check source records are
stored in review tables. Only fully verified institutes and courses are
promoted into the app-facing institutes/institute_courses tables.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from domain_tiers import assign_tiers
from load_family_batch import warn_near_matches

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED_DATABASE = REPO_ROOT / "assets/data/career_path.db"
DEFAULT_RESEARCH_DIR = (
    REPO_ROOT / "research/state_data/india-coverage-20261108"
)
WAVE_DIR_NAME = "verification-wave-04"
SOURCE_DB_USER_VERSION = 8
WEBSITE_CHECK_CSV = "website-url-check/manual-review-websites.csv"
SOURCE_AUDIT_JSON = "manual-review-source-audit.json"
WEBSITE_CHECK_BATCH = {
    "run_id": "website-url-check-2026-11-09",
    "spreadsheet_url": (
        "https://docs.google.com/spreadsheets/d/"
        "1f6azxYBPwuXcwWb6EqsytTeowcCX8T6pMmnEyaWDhDs/edit"
    ),
    "checked_at_utc": "2026-11-09T06:41:24.707Z",
    "total_rows": 1455,
    "counts": {
        "FETCH_ERROR": 151,
        "NO_URL_IN_SOURCE": 80,
        "REACHABLE": 1170,
        "RESPONDS_BUT_BLOCKED": 43,
        "RESPONDS_PAGE_ERROR": 6,
        "RESPONDS_SERVER_ERROR": 5,
    },
    "changed_count": 388,
    "same_count": 1067,
    "source_note": (
        "Per-institute second-pass HTTP outcomes were imported from the Google "
        "Apps Script Cross-check tab CSV. Result counts and SAME/CHANGED totals "
        "match the Cross-check Summary."
    ),
}

VERIFIED_COURSE_STATUSES = {"verified", "verified_programme_family"}
REQUIRED_INSTITUTE_VERIFICATION = {
    "record_status": "verified",
    "website_verification_status": "verified",
    "district_verification_status": "verified_official_website",
    "description_verification_status": "verified_official_website",
    "course_catalogue_status": "verified_official_website",
}
STATE_ALIASES = {"keralam": "Kerala"}
CITY_OVERRIDES = {
    # The official college contact page identifies Vandanam as its location.
    "keralam-t-d-medical-college-alleppey-allappuzha-alleppey-allappuzha": (
        "Vandanam"
    ),
}
EXTRA_OFFICIAL_LOCATION_DISTRICTS = {
    # The Government of India DILRMP district list gives Mahe LGD code 599.
    ("IN-PY", "mahe"): (
        599,
        "Mahe",
        "https://dilrmp.gov.in/dilrmpold/dashboard/district-list-dashboard",
    ),
}


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def clean_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())


def clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    return value or None


def canonical_state(connection: sqlite3.Connection, value: Any) -> str | None:
    state = clean_text(value)
    if not state:
        return None
    state = STATE_ALIASES.get(state.casefold(), state)
    row = connection.execute(
        "SELECT name FROM states WHERE lower(name) = lower(?) LIMIT 1",
        (state,),
    ).fetchone()
    return str(row[0]) if row else state


def normalized_city(candidate_id: str, value: Any) -> str | None:
    override = CITY_OVERRIDES.get(candidate_id)
    if override:
        return override
    city = clean_text(value)
    if city and city.isupper():
        return city.title()
    return city


def ranking_source_url(category: str, rank_band: str | None) -> str:
    category_key = category.casefold()
    if category_key == "management":
        slug = "ManagementRanking.html"
    elif category_key == "dental":
        slug = "DentalRanking.html"
    elif category_key == "college":
        slug = (
            "CollegeRanking200.html"
            if rank_band and rank_band.startswith("151")
            else "CollegeRanking.html"
        )
    elif category_key == "overall":
        slug = "OverallRanking.html"
    elif category_key == "research":
        slug = "ResearchRanking.html"
    elif category_key == "engineering":
        slug = "EngineeringRanking.html"
    elif category_key == "architecture and planning":
        slug = "ArchitectureRanking.html"
    elif category_key == "innovation":
        slug = "InnovationRanking50.html"
    elif category_key == "sdg institutions":
        slug = "SDGInstitutionsRanking50.html"
    else:
        raise ValueError(f"No official NIRF source mapping for category {category!r}")
    return f"https://www.nirfindia.org/Rankings/2025/{slug}"


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return payload


def ensure_schema(connection: sqlite3.Connection) -> None:
    statements = (
        """
        CREATE TABLE IF NOT EXISTS state_institute_research_candidates (
            candidate_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT,
            district TEXT,
            state TEXT,
            source_state TEXT,
            institution_type TEXT,
            website TEXT,
            description TEXT,
            record_status TEXT NOT NULL,
            website_verification_status TEXT,
            district_verification_status TEXT,
            description_verification_status TEXT,
            course_catalogue_status TEXT,
            source_run_id TEXT,
            source_generated_on TEXT,
            review_notes_json TEXT NOT NULL DEFAULT '[]',
            discovery_json TEXT NOT NULL,
            verification_json TEXT NOT NULL,
            imported_at_utc TEXT NOT NULL
        )
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_state_research_location
            ON state_institute_research_candidates(state, district, city)
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_state_research_status
            ON state_institute_research_candidates(record_status)
        """,

        """
        CREATE TABLE IF NOT EXISTS state_institute_research_courses (
            course_id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL REFERENCES
                state_institute_research_candidates(candidate_id)
                ON DELETE CASCADE,
            name TEXT NOT NULL,
            level TEXT,
            credential TEXT,
            specialization TEXT,
            duration TEXT,
            mode TEXT,
            eligibility TEXT,
            official_course_url TEXT,
            verification_status TEXT,
            mapping_gap TEXT,
            career_path_mappings_json TEXT NOT NULL DEFAULT '[]'
        )
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_state_research_courses_candidate
            ON state_institute_research_courses(candidate_id, name)
        """,

        """
        CREATE TABLE IF NOT EXISTS state_institute_research_sources (
            candidate_id TEXT NOT NULL REFERENCES
                state_institute_research_candidates(candidate_id)
                ON DELETE CASCADE,
            source_type TEXT NOT NULL,
            source_url TEXT NOT NULL,
            supports TEXT,
            PRIMARY KEY(candidate_id, source_type, source_url)
        )
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_state_research_sources_candidate
            ON state_institute_research_sources(candidate_id)
        """,

        """
        CREATE TABLE IF NOT EXISTS state_institute_website_checks (
            candidate_id TEXT PRIMARY KEY REFERENCES
                state_institute_research_candidates(candidate_id)
                ON DELETE CASCADE,
            website_url TEXT,
            saved_website_verification_status TEXT,
            http_response_code INTEGER,
            http_check_result TEXT,
            site_responded INTEGER,
            page_reachable INTEGER,
            content_type TEXT,
            response_bytes INTEGER,
            checked_at_utc TEXT,
            error TEXT
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS state_institute_website_check_batches (
            run_id TEXT PRIMARY KEY,
            spreadsheet_url TEXT NOT NULL,
            checked_at_utc TEXT NOT NULL,
            total_rows INTEGER NOT NULL,
            result_counts_json TEXT NOT NULL,
            changed_count INTEGER,
            same_count INTEGER,
            source_note TEXT NOT NULL
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS state_institute_research_import_runs (
            run_id TEXT PRIMARY KEY,
            source_directory TEXT NOT NULL,
            source_database_sha256 TEXT NOT NULL,
            source_database_user_version INTEGER NOT NULL,
            imported_at_utc TEXT NOT NULL,
            candidate_count INTEGER NOT NULL,
            verified_institute_count INTEGER NOT NULL,
            verified_course_count INTEGER NOT NULL,
            website_source_row_count INTEGER NOT NULL,
            research_course_count INTEGER NOT NULL
        )
        """,
    )
    for statement in statements:
        connection.execute(statement)
    connection.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS idx_institutes_source_id
           ON institutes(source_id) WHERE source_id IS NOT NULL"""
    )


def read_research(research_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    wave_dir = research_dir / WAVE_DIR_NAME
    files = sorted(wave_dir.glob("*.json"))
    if not files:
        raise ValueError(f"No state JSON files found under {wave_dir}")

    records: list[dict[str, Any]] = []
    metadata: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for path in files:
        payload = load_json(path)
        file_meta = payload.get("metadata")
        institutions = payload.get("institutions")
        if not isinstance(file_meta, dict) or not isinstance(institutions, list):
            raise ValueError(f"{path}: expected metadata and institutions list")
        if file_meta.get("source_database_user_version") != SOURCE_DB_USER_VERSION:
            raise ValueError(f"{path}: unexpected source database version")
        metadata.append(file_meta)
        for record in institutions:
            if not isinstance(record, dict):
                raise ValueError(f"{path}: non-object candidate")
            candidate_id = clean_text(record.get("id"))
            if not candidate_id:
                raise ValueError(f"{path}: candidate has no id")
            if candidate_id in seen_ids:
                raise ValueError(f"Duplicate state candidate id: {candidate_id}")
            seen_ids.add(candidate_id)
            record["_source_file"] = path.name
            record["_metadata"] = file_meta
            records.append(record)
    source_hashes = {
        item.get("source_database_sha256") for item in metadata
    }
    if len(source_hashes) != 1 or not next(iter(source_hashes)):
        raise ValueError("State files do not share one source DB fingerprint")
    return records, metadata


def validate_verified_record(record: dict[str, Any], career_nodes: dict[int, str]) -> None:
    verification = record.get("verification")
    discovery = record.get("discovery_record")
    if not isinstance(verification, dict) or not isinstance(discovery, dict):
        raise ValueError(f"{record['id']}: missing verification/discovery object")
    if record.get("status") != "verified":
        raise ValueError(f"{record['id']}: attempted to promote a non-verified row")
    for field, expected in REQUIRED_INSTITUTE_VERIFICATION.items():
        if verification.get(field) != expected:
            raise ValueError(
                f"{record['id']}: expected {field}={expected!r}; "
                f"got {verification.get(field)!r}"
            )
    for field in ("nirf_name", "official_website", "description", "district"):
        if not clean_text(verification.get(field)):
            raise ValueError(f"{record['id']}: verified record missing {field}")
    courses = verification.get("courses")
    if not isinstance(courses, list) or not courses:
        raise ValueError(f"{record['id']}: verified record has no courses")
    seen_courses: set[str] = set()
    for course in courses:
        if not isinstance(course, dict):
            raise ValueError(f"{record['id']}: non-object course")
        course_id = clean_text(course.get("course_id"))
        if not course_id or course_id in seen_courses:
            raise ValueError(f"{record['id']}: missing or duplicate course id")
        seen_courses.add(course_id)
        for field in ("name", "level", "official_course_url"):
            if not clean_text(course.get(field)):
                raise ValueError(f"{record['id']}/{course_id}: missing {field}")
        if course.get("verification_status") not in VERIFIED_COURSE_STATUSES:
            raise ValueError(
                f"{record['id']}/{course_id}: course is not verified"
            )
        for mapping in course.get("career_path_mappings", []):
            node_id = mapping.get("career_node_id")
            if node_id not in career_nodes:
                raise ValueError(
                    f"{record['id']}/{course_id}: unknown career node {node_id}"
                )
            if mapping.get("career_node_slug") != career_nodes[node_id]:
                raise ValueError(
                    f"{record['id']}/{course_id}: career node slug mismatch"
                )


def exact_existing_institute_id(
    connection: sqlite3.Connection, record: dict[str, Any], state: str
) -> int | None:
    discovery = record["discovery_record"]
    expected_name = clean_name(
        record["verification"].get("nirf_name")
        or discovery.get("nirf_name")
    )
    matches: set[int] = set()
    for item in discovery.get("existing_database_records", []):
        if not isinstance(item, dict):
            continue
        institute_id = item.get("database_id", item.get("id"))
        basis = str(item.get("match_basis") or item.get("match_method") or "")
        if not isinstance(institute_id, int) or not basis.startswith("exact"):
            continue
        existing = connection.execute(
            "SELECT id, name, state FROM institutes WHERE id = ?",
            (institute_id,),
        ).fetchone()
        if not existing:
            raise ValueError(f"{record['id']}: matched institute {institute_id} is absent")
        if clean_name(existing["name"]) != expected_name:
            raise ValueError(
                f"{record['id']}: exact-name match no longer matches "
                f"database row {institute_id}"
            )
        if clean_text(existing["state"]) and clean_name(existing["state"]) != clean_name(state):
            raise ValueError(
                f"{record['id']}: exact-name match state conflicts with DB"
            )
        matches.add(institute_id)

    if len(matches) > 1:
        raise ValueError(f"{record['id']}: multiple exact institute matches")
    if matches:
        return next(iter(matches))

    # Source IDs make reruns idempotent, and this name/state fallback protects
    # against duplicates when the inventory did not carry a database match.
    by_source = connection.execute(
        "SELECT id FROM institutes WHERE source_id = ?", (record["id"],)
    ).fetchone()
    if by_source:
        return int(by_source[0])
    candidates = [
        int(row[0])
        for row in connection.execute(
            "SELECT id, name FROM institutes WHERE lower(state) = lower(?)",
            (state,),
        )
        if clean_name(row[1]) == expected_name
    ]
    if len(candidates) > 1:
        raise ValueError(f"{record['id']}: ambiguous normalized institute match")
    return candidates[0] if candidates else None


def insert_or_update_core_institute(
    connection: sqlite3.Connection,
    record: dict[str, Any],
    state: str,
    city: str | None,
) -> tuple[int, bool]:
    verification = record["verification"]
    discovery = record["discovery_record"]
    institute_id = exact_existing_institute_id(connection, record, state)
    source_id_conflict = connection.execute(
        "SELECT id FROM institutes WHERE source_id = ?", (record["id"],)
    ).fetchone()
    if source_id_conflict and institute_id != int(source_id_conflict[0]):
        raise ValueError(f"{record['id']}: source_id belongs to another institute")

    values = (
        clean_text(verification["nirf_name"]),
        city,
        clean_text(verification["official_website"]),
        clean_text(verification["description"]),
        record["id"],
        clean_text(verification["district"]),
        state,
        clean_text(discovery.get("institution_type")),
    )
    if institute_id is None:
        cursor = connection.execute(
            """INSERT INTO institutes(
                name, city, website, description, source_id,
                district, state, institution_type
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            values,
        )
        warn_near_matches(connection, int(cursor.lastrowid))
        return int(cursor.lastrowid), True

    connection.execute(
        """UPDATE institutes
           SET name = ?, city = ?, website = ?, description = ?,
               source_id = ?, district = ?, state = ?,
               institution_type = COALESCE(institution_type, ?)
           WHERE id = ?""",
        (*values, institute_id),
    )
    return institute_id, False


def ensure_research_tables(
    connection: sqlite3.Connection,
    records: list[dict[str, Any]],
    audit_payload: dict[str, Any],
    website_rows: list[dict[str, str]],
    imported_at: str,
) -> tuple[int, int, int]:
    audit_records = {
        row["institution_id"]: row
        for row in audit_payload.get("institutions", [])
        if isinstance(row, dict) and row.get("institution_id")
    }

    candidate_values: list[tuple[Any, ...]] = []
    course_values: list[tuple[Any, ...]] = []
    source_values: dict[tuple[str, str, str], str | None] = {}
    for record in records:
        candidate_id = record["id"]
        discovery = record.get("discovery_record") or {}
        verification = record.get("verification") or {}
        metadata = record["_metadata"]
        audit = audit_records.get(candidate_id, {})
        state = canonical_state(connection, discovery.get("state"))
        city = normalized_city(candidate_id, discovery.get("nirf_city"))
        name = clean_text(
            verification.get("nirf_name") or discovery.get("nirf_name")
        )
        if not name:
            raise ValueError(f"{candidate_id}: candidate has no name")
        website = clean_text(
            verification.get("official_website")
            or discovery.get("official_website_url")
            or discovery.get("official_website")
        )
        if isinstance(discovery.get("official_website"), dict):
            website = website or clean_text(
                discovery["official_website"].get("url")
            )
        description = clean_text(
            verification.get("description") or discovery.get("description")
        )
        candidate_values.append(
            (
                candidate_id,
                name,
                city,
                clean_text(verification.get("district") or discovery.get("district")),
                state,
                clean_text(discovery.get("state")),
                clean_text(discovery.get("institution_type")),
                website,
                description,
                clean_text(record.get("status")) or "unknown",
                clean_text(verification.get("website_verification_status")),
                clean_text(verification.get("district_verification_status")),
                clean_text(verification.get("description_verification_status")),
                clean_text(verification.get("course_catalogue_status")),
                clean_text(metadata.get("run_id")),
                clean_text(metadata.get("generated_on")),
                json_text(audit.get("manual_review_notes", [])),
                json_text(discovery),
                json_text(verification),
                imported_at,
            )
        )

        for course in verification.get("courses", []) or []:
            if not isinstance(course, dict):
                continue
            course_id = clean_text(course.get("course_id"))
            course_name = clean_text(course.get("name"))
            if not course_id or not course_name:
                # Keep malformed entries in the raw verification JSON; do not
                # manufacture a course ID or present an incomplete row.
                continue
            course_values.append(
                (
                    course_id,
                    candidate_id,
                    course_name,
                    clean_text(course.get("level")),
                    clean_text(course.get("credential")),
                    clean_text(course.get("specialization")),
                    clean_text(course.get("duration")),
                    clean_text(course.get("mode")),
                    clean_text(course.get("eligibility")),
                    clean_text(course.get("official_course_url")),
                    clean_text(course.get("verification_status")),
                    clean_text(course.get("mapping_gap")),
                    json_text(course.get("career_path_mappings", [])),
                )
            )

        def add_source(kind: str, url: Any, supports: Any = None) -> None:
            source_url = clean_text(url)
            if not source_url:
                return
            support_text = (
                "; ".join(str(x) for x in supports if x)
                if isinstance(supports, list)
                else clean_text(supports)
            )
            key = (candidate_id, kind, source_url)
            previous = source_values.get(key)
            if previous and support_text and support_text not in previous:
                support_text = f"{previous}; {support_text}"
            elif not support_text:
                support_text = previous
            source_values[key] = support_text

        for url in discovery.get("government_listing_sources", []) or []:
            add_source("government_listing", url)
        for url in verification.get("government_listing_sources", []) or []:
            add_source("government_listing", url)
        for url in discovery.get("location_evidence_sources", []) or []:
            add_source("location_evidence", url)
        for item in verification.get("verification_sources", []) or []:
            if isinstance(item, dict):
                add_source(
                    clean_text(item.get("type")) or "verification",
                    item.get("url"),
                    item.get("supports"),
                )
        for item in verification.get("website_search_evidence", []) or []:
            if isinstance(item, dict):
                add_source(
                    "website_search_evidence",
                    item.get("url"),
                    item.get("result") or item.get("query"),
                )
        for item in discovery.get("source_listing_records", []) or []:
            if isinstance(item, dict):
                add_source(
                    "source_listing_record",
                    item.get("listing_url") or item.get("url"),
                    item.get("name") or item.get("address"),
                )
        audit_website = audit.get("official_website", {})
        if isinstance(audit_website, dict):
            add_source(
                "saved_website_audit",
                audit_website.get("url"),
                audit_website.get("verification_status"),
            )
        audit_listing = audit.get("government_listing", {})
        if isinstance(audit_listing, dict):
            for url in audit_listing.get("source_urls", []) or []:
                add_source("saved_government_listing_audit", url)
        if (
            canonical_state(connection, discovery.get("state")) == "Puducherry"
            and clean_name(verification.get("district") or discovery.get("district"))
            == "mahe"
        ):
            add_source(
                "official_location_directory",
                EXTRA_OFFICIAL_LOCATION_DISTRICTS[("IN-PY", "mahe")][2],
                "Government of India DILRMP district list reports Mahe as LGD district 599.",
            )

    connection.executemany(
        """INSERT INTO state_institute_research_candidates(
            candidate_id, name, city, district, state, source_state,
            institution_type, website, description, record_status,
            website_verification_status, district_verification_status,
            description_verification_status, course_catalogue_status,
            source_run_id, source_generated_on, review_notes_json,
            discovery_json, verification_json, imported_at_utc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(candidate_id) DO UPDATE SET
            name=excluded.name, city=excluded.city, district=excluded.district,
            state=excluded.state, source_state=excluded.source_state,
            institution_type=excluded.institution_type,
            website=excluded.website, description=excluded.description,
            record_status=excluded.record_status,
            website_verification_status=excluded.website_verification_status,
            district_verification_status=excluded.district_verification_status,
            description_verification_status=excluded.description_verification_status,
            course_catalogue_status=excluded.course_catalogue_status,
            source_run_id=excluded.source_run_id,
            source_generated_on=excluded.source_generated_on,
            review_notes_json=excluded.review_notes_json,
            discovery_json=excluded.discovery_json,
            verification_json=excluded.verification_json,
            imported_at_utc=excluded.imported_at_utc""",
        candidate_values,
    )
    connection.executemany(
        """INSERT INTO state_institute_research_courses(
            course_id, candidate_id, name, level, credential, specialization,
            duration, mode, eligibility, official_course_url,
            verification_status, mapping_gap, career_path_mappings_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(course_id) DO UPDATE SET
            candidate_id=excluded.candidate_id, name=excluded.name,
            level=excluded.level, credential=excluded.credential,
            specialization=excluded.specialization, duration=excluded.duration,
            mode=excluded.mode, eligibility=excluded.eligibility,
            official_course_url=excluded.official_course_url,
            verification_status=excluded.verification_status,
            mapping_gap=excluded.mapping_gap,
            career_path_mappings_json=excluded.career_path_mappings_json""",
        course_values,
    )
    connection.executemany(
        """INSERT INTO state_institute_research_sources(
            candidate_id, source_type, source_url, supports
        ) VALUES (?, ?, ?, ?)
        ON CONFLICT(candidate_id, source_type, source_url)
        DO UPDATE SET supports=excluded.supports""",
        [(*key, supports) for key, supports in sorted(source_values.items())],
    )

    website_values = [
        (
            row["institution_id"],
            clean_text(row.get("website_url")),
            clean_text(row.get("saved_website_verification_status")),
        )
        for row in website_rows
    ]
    connection.executemany(
        """INSERT INTO state_institute_website_checks(
            candidate_id, website_url, saved_website_verification_status
        ) VALUES (?, ?, ?)
        ON CONFLICT(candidate_id) DO UPDATE SET
            website_url=excluded.website_url,
            saved_website_verification_status=
                excluded.saved_website_verification_status""",
        website_values,
    )
    batch = WEBSITE_CHECK_BATCH
    connection.execute(
        """INSERT INTO state_institute_website_check_batches(
            run_id, spreadsheet_url, checked_at_utc, total_rows,
            result_counts_json, changed_count, same_count, source_note
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(run_id) DO UPDATE SET
            spreadsheet_url=excluded.spreadsheet_url,
            checked_at_utc=excluded.checked_at_utc,
            total_rows=excluded.total_rows,
            result_counts_json=excluded.result_counts_json,
            changed_count=excluded.changed_count,
            same_count=excluded.same_count,
            source_note=excluded.source_note""",
        (
            batch["run_id"],
            batch["spreadsheet_url"],
            batch["checked_at_utc"],
            batch["total_rows"],
            json_text(batch["counts"]),
            batch["changed_count"],
            batch["same_count"],
            batch["source_note"],
        ),
    )
    return len(candidate_values), len(course_values), len(source_values)


def resolve_district(
    connection: sqlite3.Connection, state: str, district: str
) -> sqlite3.Row | None:
    state_row = connection.execute(
        "SELECT code FROM states WHERE lower(name) = lower(?) LIMIT 1", (state,)
    ).fetchone()
    if not state_row:
        return None
    row = connection.execute(
        """SELECT lgd_code, name, state_code FROM districts
           WHERE state_code = ? AND lower(name) = lower(?) LIMIT 1""",
        (state_row[0], district),
    ).fetchone()
    if row:
        return row

    extra = EXTRA_OFFICIAL_LOCATION_DISTRICTS.get(
        (str(state_row[0]), district.casefold())
    )
    if not extra:
        return None
    lgd_code, official_name, source_url = extra
    existing = connection.execute(
        "SELECT lgd_code, state_code, name FROM districts WHERE lgd_code = ?",
        (lgd_code,),
    ).fetchone()
    if existing and (
        existing["state_code"] != state_row[0]
        or clean_name(existing["name"]) != clean_name(official_name)
    ):
        raise ValueError(f"District LGD code {lgd_code} conflicts with existing DB")
    if not existing:
        connection.execute(
            "INSERT INTO districts(lgd_code, state_code, name) VALUES (?, ?, ?)",
            (lgd_code, state_row[0], official_name),
        )
    return connection.execute(
        "SELECT lgd_code, name, state_code FROM districts WHERE lgd_code = ?",
        (lgd_code,),
    ).fetchone()


def add_campus_location(
    connection: sqlite3.Connection,
    institute_id: int,
    record: dict[str, Any],
    state: str,
    city: str | None,
    generated_on: str,
) -> bool:
    district = clean_text(record["verification"].get("district"))
    if not city or not district:
        return False
    district_row = resolve_district(connection, state, district)
    if not district_row:
        return False

    place = connection.execute(
        """SELECT id FROM places
           WHERE district_lgd = ? AND lower(name) = lower(?) LIMIT 1""",
        (district_row["lgd_code"], city),
    ).fetchone()
    if place:
        place_id = int(place[0])
    else:
        kind = "city"
        is_district_hq = int(clean_name(city) == clean_name(district_row["name"]))
        cursor = connection.execute(
            """INSERT INTO places(district_lgd, name, kind, is_district_hq)
               VALUES (?, ?, ?, ?)""",
            (district_row["lgd_code"], city, kind, is_district_hq),
        )
        place_id = int(cursor.lastrowid)

    verification = record["verification"]
    location_url = None
    for source in verification.get("verification_sources", []) or []:
        if not isinstance(source, dict):
            continue
        source_type = str(source.get("type") or "").casefold()
        if any(word in source_type for word in ("location", "contact", "address")):
            location_url = clean_text(source.get("url"))
            if location_url:
                break
    if not location_url:
        location_url = clean_text(verification.get("official_website"))

    existing_campus = connection.execute(
        """SELECT id FROM campuses
           WHERE institute_id = ? AND place_id = ? LIMIT 1""",
        (institute_id, place_id),
    ).fetchone()
    if existing_campus:
        connection.execute(
            """UPDATE campuses SET source_url = ?, verified_at = ?, is_main = 1
               WHERE id = ?""",
            (location_url, generated_on, existing_campus[0]),
        )
        return False

    has_main = connection.execute(
        "SELECT 1 FROM campuses WHERE institute_id = ? AND is_main = 1 LIMIT 1",
        (institute_id,),
    ).fetchone()
    connection.execute(
        """INSERT INTO campuses(
            institute_id, name, place_id, is_main, source_url, verified_at
        ) VALUES (?, ?, ?, ?, ?, ?)""",
        (
            institute_id,
            clean_text(record["discovery_record"].get("campus_name")),
            place_id,
            0 if has_main else 1,
            location_url,
            generated_on,
        ),
    )
    return True


def import_verified_core(
    connection: sqlite3.Connection, records: list[dict[str, Any]]
) -> tuple[int, int, int, int, int]:
    career_nodes = {
        int(row["id"]): str(row["slug"])
        for row in connection.execute("SELECT id, slug FROM career_nodes")
    }
    verified_records = [row for row in records if row.get("status") == "verified"]
    total_courses = sum(
        len((row.get("verification") or {}).get("courses", []))
        for row in verified_records
    )
    new_institutes = 0
    reused_institutes = 0
    courses_inserted = 0
    campuses_added = 0
    rankings_imported = 0
    for record in verified_records:
        validate_verified_record(record, career_nodes)
        verification = record["verification"]
        discovery = record["discovery_record"]
        state = canonical_state(connection, discovery.get("state"))
        if not state:
            raise ValueError(f"{record['id']}: state not in the DB state list")
        city = normalized_city(record["id"], discovery.get("nirf_city"))
        institute_id, inserted = insert_or_update_core_institute(
            connection, record, state, city
        )
        if inserted:
            new_institutes += 1
        else:
            reused_institutes += 1

        for category in discovery.get("participating_categories", []) or []:
            category = clean_text(category)
            if category:
                connection.execute(
                    """INSERT OR IGNORE INTO institute_categories(
                        institute_id, category
                    ) VALUES (?, ?)""",
                    (institute_id, category),
                )

        for ranking in discovery.get("rankings", []) or []:
            year = ranking.get("year")
            category = clean_text(ranking.get("category"))
            rank = ranking.get("rank")
            rank_band = clean_text(ranking.get("rank_band"))
            if not isinstance(year, int) or not category:
                continue
            source_url = ranking_source_url(category, rank_band)
            connection.execute(
                """INSERT INTO institute_rankings(
                    institute_id, system, year, category, nirf_institute_id,
                    rank, rank_band, score, source_url
                ) VALUES (?, 'NIRF', ?, ?, NULL, ?, ?, NULL, ?)
                ON CONFLICT(institute_id, system, year, category)
                DO UPDATE SET rank=excluded.rank, rank_band=excluded.rank_band,
                    source_url=excluded.source_url""",
                (
                    institute_id,
                    year,
                    category,
                    rank if isinstance(rank, int) else None,
                    rank_band,
                    source_url,
                ),
            )
            rankings_imported += 1

        for course in verification["courses"]:
            course_id = course["course_id"]
            existing = connection.execute(
                "SELECT * FROM institute_courses WHERE source_id = ?",
                (course_id,),
            ).fetchone()
            expected_course_values = (
                institute_id,
                clean_text(course["name"]),
                clean_text(course["level"]),
                clean_text(course.get("credential")),
                clean_text(course.get("specialization")),
                clean_text(course.get("duration")),
                clean_text(course.get("mode")),
                clean_text(course.get("eligibility")),
                clean_text(course["official_course_url"]),
                course["verification_status"],
                clean_text(course.get("mapping_gap")),
            )
            if existing and int(existing["institute_id"]) != institute_id:
                raise ValueError(f"{course_id}: source ID belongs to another institute")
            if existing:
                connection.execute(
                    """UPDATE institute_courses SET
                        name=?, level=?, credential=?, specialization=?, duration=?,
                        mode=?, eligibility=?, official_course_url=?,
                        verification_status=?, mapping_gap=?
                        WHERE source_id=?""",
                    (*expected_course_values[1:], course_id),
                )
                course_row_id = int(existing["id"])
            else:
                cursor = connection.execute(
                    """INSERT INTO institute_courses(
                        source_id, institute_id, name, level, credential,
                        specialization, duration, mode, eligibility,
                        official_course_url, verification_status, mapping_gap
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (course_id, *expected_course_values),
                )
                course_row_id = int(cursor.lastrowid)
                courses_inserted += 1

            for mapping in course.get("career_path_mappings", []) or []:
                node_id = mapping["career_node_id"]
                connection.execute(
                    """INSERT OR IGNORE INTO course_career_nodes(
                        course_id, node_id, relation, confidence, mapping_status
                    ) VALUES (?, ?, ?, ?, ?)""",
                    (
                        course_row_id,
                        node_id,
                        clean_text(mapping.get("relation")) or "related",
                        clean_text(mapping.get("confidence")) or "medium",
                        clean_text(mapping.get("mapping_status")) or "unreviewed",
                    ),
                )
                connection.execute(
                    """INSERT OR IGNORE INTO node_institutes(node_id, institute_id)
                       VALUES (?, ?)""",
                    (node_id, institute_id),
                )

        if add_campus_location(
            connection,
            institute_id,
            record,
            state,
            city,
            str(record["_metadata"].get("generated_on") or ""),
        ):
            campuses_added += 1

    return (
        len(verified_records),
        new_institutes,
        courses_inserted,
        campuses_added,
        rankings_imported,
    )


def load_website_rows(research_dir: Path) -> list[dict[str, str]]:
    path = research_dir / WEBSITE_CHECK_CSV
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != WEBSITE_CHECK_BATCH["total_rows"]:
        raise ValueError(
            f"Expected {WEBSITE_CHECK_BATCH['total_rows']} website rows; got {len(rows)}"
        )
    ids = [row.get("institution_id", "") for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("Website source rows have empty or duplicate institution IDs")
    return rows


def import_research(
    database_path: Path, research_dir: Path, apply: bool
) -> dict[str, Any]:
    records, metadata = read_research(research_dir)
    website_rows = load_website_rows(research_dir)
    audit_payload = load_json(research_dir / SOURCE_AUDIT_JSON)
    if len(audit_payload.get("institutions", [])) != len(website_rows):
        raise ValueError("Website CSV and saved source audit row counts differ")
    research_ids = {row["id"] for row in records}
    website_ids = {row["institution_id"] for row in website_rows}
    audit_ids = {
        row.get("institution_id")
        for row in audit_payload.get("institutions", [])
        if isinstance(row, dict)
    }
    if not website_ids.issubset(research_ids):
        raise ValueError(
            f"Website rows missing state candidate IDs: "
            f"{sorted(website_ids - research_ids)[:5]}"
        )
    if website_ids != audit_ids:
        raise ValueError("Website CSV and saved website-audit IDs do not match")

    research_course_ids = [
        course.get("course_id")
        for row in records
        for course in (row.get("verification", {}).get("courses") or [])
        if isinstance(course, dict) and course.get("course_id")
    ]
    if len(research_course_ids) != len(set(research_course_ids)):
        raise ValueError("State research course IDs are not globally unique")

    status_counts = Counter(row.get("status") for row in records)
    verified = [row for row in records if row.get("status") == "verified"]
    verified_courses = sum(
        len(row.get("verification", {}).get("courses", [])) for row in verified
    )
    research_courses = sum(
        len(row.get("verification", {}).get("courses", []) or [])
        for row in records
    )
    source_hash = str(metadata[0]["source_database_sha256"])
    summary: dict[str, Any] = {
        "state_files": len(metadata),
        "research_candidates": len(records),
        "statuses": dict(status_counts),
        "verified_institutes": len(verified),
        "verified_courses": verified_courses,
        "all_research_courses": research_courses,
        "website_source_rows": len(website_rows),
        "source_database_sha256": source_hash,
        "applied": apply,
    }
    if not apply:
        return summary

    database_sha256 = hashlib.sha256(database_path.read_bytes()).hexdigest()
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        original_user_version = int(
            connection.execute("PRAGMA user_version").fetchone()[0]
        )
        if original_user_version not in (SOURCE_DB_USER_VERSION, 9):
            raise ValueError(
                f"Expected database version 8 or 9, got {original_user_version}"
            )
        if original_user_version == SOURCE_DB_USER_VERSION and database_sha256 != source_hash:
            raise ValueError(
                "Research package was built from a different database snapshot: "
                f"expected {source_hash}, found {database_sha256}"
            )
        if original_user_version == 9:
            prior_import = connection.execute(
                """SELECT source_database_sha256
                   FROM state_institute_research_import_runs
                   WHERE run_id = ?""",
                ("india-state-research-wave-04",),
            ).fetchone()
            if not prior_import or prior_import[0] != source_hash:
                raise ValueError(
                    "Version 9 database has no matching state research import record"
                )
        baseline_foreign_key_errors = {
            tuple(row) for row in connection.execute("PRAGMA foreign_key_check")
        }
        connection.execute("BEGIN IMMEDIATE")
        ensure_schema(connection)

        imported_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        candidate_count, research_course_count, source_count = ensure_research_tables(
            connection,
            records,
            audit_payload,
            website_rows,
            imported_at,
        )
        (
            verified_count,
            new_count,
            course_count,
            campus_count,
            ranking_count,
        ) = import_verified_core(connection, records)
        # New career links move institutes onto (or up) the college ladders.
        assign_tiers(connection)
        foreign_key_errors = {
            tuple(row) for row in connection.execute("PRAGMA foreign_key_check")
        }
        introduced_foreign_key_errors = (
            foreign_key_errors - baseline_foreign_key_errors
        )
        if introduced_foreign_key_errors:
            raise ValueError(
                "Database has foreign-key errors after import: "
                f"{sorted(introduced_foreign_key_errors)[:5]}"
            )

        connection.execute(
            """INSERT INTO state_institute_research_import_runs(
                run_id, source_directory, source_database_sha256,
                source_database_user_version, imported_at_utc,
                candidate_count, verified_institute_count,
                verified_course_count, website_source_row_count,
                research_course_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                source_directory=excluded.source_directory,
                source_database_sha256=excluded.source_database_sha256,
                source_database_user_version=excluded.source_database_user_version,
                imported_at_utc=excluded.imported_at_utc,
                candidate_count=excluded.candidate_count,
                verified_institute_count=excluded.verified_institute_count,
                verified_course_count=excluded.verified_course_count,
                website_source_row_count=excluded.website_source_row_count,
                research_course_count=excluded.research_course_count""",
            (
                "india-state-research-wave-04",
                str(research_dir / WAVE_DIR_NAME),
                source_hash,
                SOURCE_DB_USER_VERSION,
                imported_at,
                candidate_count,
                verified_count,
                course_count,
                len(website_rows),
                research_course_count,
            ),
        )
        connection.execute("PRAGMA user_version = 9")
        connection.commit()
        summary.update(
            {
                "promoted_institutes": verified_count,
                "new_institutes": new_count,
                "promoted_courses_inserted": course_count,
                "verified_campuses_added": campus_count,
                "verified_rankings_imported": ranking_count,
                "existing_institutes_reused": verified_count - new_count,
                "research_sources": source_count,
            }
        )
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True,
                        help="a working copy of the full archive, never the shipped file")
    parser.add_argument("--research-dir", type=Path, default=DEFAULT_RESEARCH_DIR)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the state research data into SQLite; default is dry-run.",
    )
    args = parser.parse_args()
    if args.database.resolve() == SHIPPED_DATABASE.resolve():
        parser.error("the shipped database no longer holds the review tables; use a copy of the full archive")
    return args


def main() -> None:
    args = parse_args()
    result = import_research(args.database, args.research_dir, args.apply)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
