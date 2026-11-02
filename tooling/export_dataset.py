#!/usr/bin/env python3
"""Export the bundled career_path.db as a versioned, reusable dataset.

Writes one CSV and one JSON per table, a manifest and a README into
dataset/career_path_<version>/ (docs/plans/DATA_EXPANSION_PLAN.md, Phase 5).

* The database is opened read-only; its SHA-256 is recorded in the manifest.
* Columns are listed explicitly: nothing is exported that was not chosen here.
* Fees, NGOs and NGO programmes below --min-confidence are left out and
  counted in the manifest, so the dataset never carries a guess. Every fee and
  NGO row keeps the URL that states it.
* Tables that do not exist yet (older DB) are skipped and listed.

Usage:
  python3 tooling/export_dataset.py [--database path] [--out-dir dataset]
                                    [--version 2026-11-02] [--min-confidence medium] [--force]
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import shutil
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audit_database import find_personal_contacts

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"
DEFAULT_OUT_DIR = REPO_ROOT / "dataset"
CONFIDENCE_RANK = {"low": 0, "medium": 1, "high": 2}


@dataclass(frozen=True)
class Export:
    name: str
    description: str
    columns: tuple[str, ...]
    sql: str                      # the full SELECT; {confidence} expands to an IN (...) list
    requires: tuple[str, ...]     # tables that must exist
    filtered: bool = False        # True when --min-confidence drops rows
    total_sql: str = ""           # row count before filtering, to report exclusions


def _select(columns: tuple[str, ...], source: str, order: str, alias: str = "") -> str:
    prefix = f"{alias}." if alias else ""
    return f"SELECT {', '.join(prefix + c for c in columns)} FROM {source} ORDER BY {order}"


_INSTITUTES = ("id", "name", "city", "district", "state", "institution_type", "website", "description")
_CLASSIFICATION = ("institute_id", "group_code", "family_slug", "ownership", "admits_students",
                   "parent_institute_id", "is_family_record", "listed", "ugc_verified", "confidence",
                   "source_url", "verified_at")
_COURSES = ("id", "source_id", "institute_id", "name", "level", "credential", "specialization",
            "duration", "mode", "eligibility", "official_course_url", "verification_status")
_RANKINGS = ("institute_id", "system", "year", "category", "rank", "rank_band", "score", "source_url")
_ACCREDITATIONS = ("institute_id", "body", "programme", "grade", "status", "valid_until", "source_url")
_NODES = ("id", "slug", "stream_id", "parent_id", "name", "intro")
_COURSE_FEES = ("id", "course_id", "academic_year", "fee_type", "label", "amount_inr", "per", "category",
                "seat_type", "source_url", "source_kind", "verified_at", "confidence", "notes")
_INSTITUTE_FEES = ("id", "institute_id", "academic_year", "fee_type", "label", "amount_inr", "per",
                   "source_url", "source_kind", "verified_at", "confidence", "notes")
_NGOS = ("id", "slug", "name", "kind", "registration_id", "website", "states", "description",
         "source_url", "verified_at", "confidence")
_PROGRAMMES = ("id", "ngo_id", "name", "type", "education_level", "eligibility", "benefit",
               "amount_inr", "application_url", "deadline_text", "states", "source_url", "verified_at")

EXPORTS: tuple[Export, ...] = (
    Export("career_nodes", "The career tree (stream roots have no parent).", _NODES,
           _select(_NODES, "career_nodes", "id"), ("career_nodes",)),
    Export("institutes", "Institutes and colleges.", _INSTITUTES,
           _select(_INSTITUTES, "institutes", "id"), ("institutes",)),
    Export("institute_classification", "Group, family and ownership of classified institutes.", _CLASSIFICATION,
           _select(_CLASSIFICATION, "institute_classification", "institute_id"),
           ("institute_classification",)),
    Export("institute_courses", "Courses offered, from each institute's official catalogue.", _COURSES,
           _select(_COURSES, "institute_courses", "id"), ("institute_courses",)),
    Export("institute_rankings", "Government (NIRF) rankings.", _RANKINGS,
           _select(_RANKINGS, "institute_rankings", "institute_id, year, category"),
           ("institute_rankings",)),
    Export("institute_accreditations", "NAAC and NBA accreditation.", _ACCREDITATIONS,
           _select(_ACCREDITATIONS, "institute_accreditations", "institute_id, body, programme"),
           ("institute_accreditations",)),
    Export("course_fees", "Official course fees; each row names the source that states it.", _COURSE_FEES,
           _select(_COURSE_FEES, "course_fees", "course_id, academic_year, fee_type, category, seat_type")
           .replace(" ORDER BY", " WHERE confidence IN ({confidence}) ORDER BY"),
           ("course_fees",), True, "SELECT COUNT(*) FROM course_fees"),
    Export("institute_fees", "Official hostel, mess and deposit fees.", _INSTITUTE_FEES,
           _select(_INSTITUTE_FEES, "institute_fees", "institute_id, academic_year, fee_type")
           .replace(" ORDER BY", " WHERE confidence IN ({confidence}) ORDER BY"),
           ("institute_fees",), True, "SELECT COUNT(*) FROM institute_fees"),
    Export("ngos", "Student-support NGOs (organisation-level public facts only).", _NGOS,
           _select(_NGOS, "ngos", "id").replace(" ORDER BY", " WHERE confidence IN ({confidence}) ORDER BY"),
           ("ngos",), True, "SELECT COUNT(*) FROM ngos"),
    Export("ngo_programmes", "Programmes run by the exported NGOs.", _PROGRAMMES,
           _select(_PROGRAMMES, "ngo_programmes p", "p.ngo_id, p.name", alias="p")
           .replace(" ORDER BY", " WHERE p.ngo_id IN (SELECT id FROM ngos WHERE confidence IN ({confidence})) ORDER BY"),
           ("ngo_programmes", "ngos"), True, "SELECT COUNT(*) FROM ngo_programmes"),
    Export("ngo_programme_career_nodes", "Career nodes each exported programme helps with.",
           ("programme_id", "node_id"),
           "SELECT programme_id, node_id FROM ngo_programme_career_nodes "
           "WHERE programme_id IN (SELECT id FROM ngo_programmes WHERE ngo_id IN "
           "(SELECT id FROM ngos WHERE confidence IN ({confidence}))) ORDER BY programme_id, node_id",
           ("ngo_programme_career_nodes", "ngo_programmes", "ngos"), True,
           "SELECT COUNT(*) FROM ngo_programme_career_nodes"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def existing_tables(db: sqlite3.Connection) -> set[str]:
    return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def allowed_confidences(minimum: str) -> list[str]:
    floor = CONFIDENCE_RANK[minimum]
    return [name for name, rank in CONFIDENCE_RANK.items() if rank >= floor]


def write_table(target: Path, export: Export, rows: list[tuple[Any, ...]]) -> dict[str, str]:
    csv_path = target / f"{export.name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(export.columns)
        writer.writerows([["" if value is None else value for value in row] for row in rows])
    json_path = target / f"{export.name}.json"
    json_path.write_text(
        json.dumps([dict(zip(export.columns, row)) for row in rows], ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    return {"csv_sha256": sha256_file(csv_path), "json_sha256": sha256_file(json_path)}


def render_readme(version: str, manifest: dict[str, Any]) -> str:
    lines = [
        f"# CareerPath dataset {version}",
        "",
        "Exported from the bundled `career_path.db` by `tooling/export_dataset.py`.",
        f"Source database SHA-256: `{manifest['database_sha256']}`.",
        f"Minimum confidence for fees, NGOs and programmes: **{manifest['min_confidence']}**.",
        "",
        "Every table is available as CSV (UTF-8, LF line endings, empty cell = unknown) and JSON (null = unknown).",
        "Fees and NGO rows carry the `source_url` that states them and a `verified_at` date; fee amounts are",
        "whole rupees (`amount_inr`) for the stated `academic_year`. Nothing in this dataset is an estimate.",
        "",
        "| Table | Rows | Columns | What it holds |",
        "|---|---|---|---|",
    ]
    for name, info in manifest["tables"].items():
        lines.append(f"| `{name}` | {info['rows']} | {', '.join(info['columns'])} | {info['description']} |")
    if manifest["skipped_tables"]:
        lines += ["", "Not yet in the database, so not exported: " + ", ".join(manifest["skipped_tables"]) + "."]
    lines += [
        "",
        "## Terms",
        "",
        "Facts come from government lists and institutions' own official pages; each row keeps its source URL.",
        "Review the source's terms before redistributing. Fees change every year: always show `academic_year`.",
        "",
    ]
    return "\n".join(lines)


def export_dataset(database: Path, out_dir: Path, version: str, min_confidence: str = "medium",
                   force: bool = False) -> dict[str, Any]:
    target = out_dir / f"career_path_{version}"
    if target.exists() and not force:
        raise FileExistsError(f"{target} already exists (use --force to replace it)")
    before = sha256_file(database)
    db = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        present = existing_tables(db)
        if {"ngos", "ngo_programmes"} <= present:
            contacts = find_personal_contacts(db)
            if contacts:
                # Organisation-level facts only: never publish a dataset that holds contact details.
                where = ", ".join(ref for ref, _ in contacts[:10])
                raise ValueError(f"NGO text holds personal contact details ({len(contacts)}): {where}")
        if target.exists():  # --force: replace the export, do not overlay stale files on it
            shutil.rmtree(target)
        confidences = allowed_confidences(min_confidence)
        marks = ", ".join("?" for _ in confidences)
        target.mkdir(parents=True, exist_ok=True)
        tables: dict[str, Any] = {}
        skipped: list[str] = []
        for export in EXPORTS:
            if not all(table in present for table in export.requires):
                skipped.append(export.name)
                continue
            sql = export.sql.replace("{confidence}", marks)
            rows = db.execute(sql, confidences if export.filtered else []).fetchall()
            info: dict[str, Any] = {"rows": len(rows), "columns": list(export.columns),
                                    "description": export.description}
            if export.filtered:
                info["excluded_below_min_confidence"] = db.execute(export.total_sql).fetchone()[0] - len(rows)
            info.update(write_table(target, export, rows))
            tables[export.name] = info
    finally:
        db.close()

    after = sha256_file(database)
    if before != after:
        raise RuntimeError("the database changed during the export")
    manifest = {
        "version": version,
        "generated_on": datetime.date.today().isoformat(),
        "database": database.name,
        "database_sha256": after,
        "min_confidence": min_confidence,
        "tables": tables,
        "skipped_tables": skipped,
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    (target / "README.md").write_text(render_readme(version, manifest), encoding="utf-8")
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--version", default=datetime.date.today().isoformat())
    parser.add_argument("--min-confidence", choices=sorted(CONFIDENCE_RANK, key=CONFIDENCE_RANK.get),
                        default="medium")
    parser.add_argument("--force", action="store_true", help="replace an existing export of the same version")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        manifest = export_dataset(args.database, args.out_dir, args.version, args.min_confidence, args.force)
    except (FileExistsError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    for name, info in manifest["tables"].items():
        excluded = info.get("excluded_below_min_confidence")
        print(f"{name:<30}{info['rows']:>7}" + (f"  ({excluded} below {args.min_confidence})" if excluded else ""))
    if manifest["skipped_tables"]:
        print("skipped (not in the database yet): " + ", ".join(manifest["skipped_tables"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
