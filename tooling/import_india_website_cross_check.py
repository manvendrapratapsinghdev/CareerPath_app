#!/usr/bin/env python3
"""Import per-institute second-pass website outcomes from the Apps Script CSV."""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED_DATABASE = REPO_ROOT / "assets/data/career_path.db"
RUN_ID = "website-url-check-2026-11-09"
SPREADSHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1f6azxYBPwuXcwWb6EqsytTeowcCX8T6pMmnEyaWDhDs/"
    "edit?gid=999895836#gid=999895836"
)
REQUIRED_COLUMNS = {
    "institution_id",
    "state",
    "institution_name",
    "website_url",
    "second_http_status",
    "second_check_result",
    "site_responded",
    "page_reachable",
    "content_type",
    "response_bytes",
    "checked_at_utc",
    "error",
    "comparison",
}


def nullable_text(value: Any) -> str | None:
    value = str(value or "").strip()
    return value or None


def nullable_int(value: Any, field: str, candidate_id: str) -> int | None:
    value = str(value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(
            f"{candidate_id}: invalid integer in {field}: {value!r}"
        ) from exc


def nullable_bool(value: Any, field: str, candidate_id: str) -> int | None:
    value = str(value or "").strip().casefold()
    if value in {"true", "1", "yes"}:
        return 1
    if value in {"false", "0", "no"}:
        return 0
    if not value:
        return None
    raise ValueError(f"{candidate_id}: invalid boolean in {field}: {value!r}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV contains no data rows")
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_csv", type=Path)
    parser.add_argument("--database", type=Path, required=True,
                        help="a working copy of the full archive, never the shipped file")
    args = parser.parse_args()
    if args.database.resolve() == SHIPPED_DATABASE.resolve():
        parser.error("the shipped database no longer holds the review tables; use a copy of the full archive")
    return args


def main() -> None:
    args = parse_args()
    rows = read_csv(args.results_csv)
    ids = [nullable_text(row.get("institution_id")) for row in rows]
    if any(candidate_id is None for candidate_id in ids):
        raise ValueError("CSV contains an empty institution_id")
    if len(set(ids)) != len(ids):
        raise ValueError("CSV contains duplicate institution_id values")

    outcomes = Counter(nullable_text(row.get("second_check_result")) for row in rows)
    comparisons = Counter(nullable_text(row.get("comparison")) for row in rows)
    checked_at = [nullable_text(row.get("checked_at_utc")) for row in rows]
    if any(value is None for value in checked_at):
        raise ValueError("CSV contains an empty checked_at_utc")
    batch_checked_at = max(value for value in checked_at if value is not None)
    try:
        for value in checked_at:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"CSV contains an invalid checked_at_utc: {exc}") from exc

    connection = sqlite3.connect(args.database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        expected = connection.execute(
            """SELECT total_rows, result_counts_json, changed_count, same_count
               FROM state_institute_website_check_batches WHERE run_id = ?""",
            (RUN_ID,),
        ).fetchone()
        if not expected:
            raise ValueError(f"Database has no batch metadata for {RUN_ID}")
        expected_counts = json.loads(expected["result_counts_json"])
        if len(rows) != expected["total_rows"]:
            raise ValueError(
                f"CSV has {len(rows)} rows; batch summary expects "
                f"{expected['total_rows']}"
            )
        normalized_outcomes = {str(key): value for key, value in outcomes.items()}
        if normalized_outcomes != expected_counts:
            raise ValueError(
                "CSV result counts differ from the saved Apps Script summary: "
                f"{normalized_outcomes} != {expected_counts}"
            )
        if comparisons.get("CHANGED", 0) != expected["changed_count"] or (
            comparisons.get("SAME", 0) != expected["same_count"]
        ):
            raise ValueError("CSV SAME/CHANGED counts differ from batch summary")

        candidate_rows = connection.execute(
            """SELECT c.candidate_id, c.state, c.name, w.website_url
               FROM state_institute_research_candidates c
               JOIN state_institute_website_checks w
                 ON w.candidate_id = c.candidate_id"""
        ).fetchall()
        candidates = {row["candidate_id"]: row for row in candidate_rows}
        csv_ids = set(ids)
        if csv_ids != set(candidates):
            raise ValueError(
                "CSV identities do not match the website-check rows: "
                f"missing={len(set(candidates) - csv_ids)}, "
                f"unexpected={len(csv_ids - set(candidates))}"
            )

        mismatches = []
        state_aliases = {"keralam": "kerala"}
        for row in rows:
            candidate_id = row["institution_id"].strip()
            saved = candidates[candidate_id]
            state = str(row.get("state") or "").strip().casefold()
            saved_state = str(saved["state"] or "").strip().casefold()
            if state_aliases.get(state, state) != state_aliases.get(
                saved_state, saved_state
            ):
                mismatches.append(f"{candidate_id}: state differs")
            if str(row.get("institution_name") or "").strip() != str(
                saved["name"] or ""
            ).strip():
                mismatches.append(f"{candidate_id}: institution name differs")
            if nullable_text(row.get("website_url")) != nullable_text(
                saved["website_url"]
            ):
                mismatches.append(f"{candidate_id}: website URL differs")
        if mismatches:
            raise ValueError(
                "CSV identity fields do not match the DB; first mismatches: "
                + "; ".join(mismatches[:5])
            )

        values = []
        for row in rows:
            candidate_id = row["institution_id"].strip()
            values.append(
                (
                    candidate_id,
                    nullable_text(row.get("website_url")),
                    nullable_int(
                        row.get("second_http_status"),
                        "second_http_status",
                        candidate_id,
                    ),
                    nullable_text(row.get("second_check_result")),
                    nullable_bool(
                        row.get("site_responded"), "site_responded", candidate_id
                    ),
                    nullable_bool(
                        row.get("page_reachable"), "page_reachable", candidate_id
                    ),
                    nullable_text(row.get("content_type")),
                    nullable_int(
                        row.get("response_bytes"), "response_bytes", candidate_id
                    ),
                    nullable_text(row.get("checked_at_utc")),
                    nullable_text(row.get("error")),
                )
            )

        source_note = (
            "Imported per-institute second-pass HTTP outcomes from the Google "
            "Apps Script Cross-check tab CSV. All 1,455 institution IDs and "
            "website URLs matched the local research rows; result counts and "
            "SAME/CHANGED totals match Cross-check Summary."
        )
        connection.execute("BEGIN IMMEDIATE")
        connection.executemany(
            """UPDATE state_institute_website_checks
               SET website_url = ?, http_response_code = ?, http_check_result = ?,
                   site_responded = ?, page_reachable = ?, content_type = ?,
                   response_bytes = ?, checked_at_utc = ?, error = ?
               WHERE candidate_id = ?""",
            [(*row[1:], row[0]) for row in values],
        )
        connection.execute(
            """UPDATE state_institute_website_check_batches
               SET spreadsheet_url = ?, checked_at_utc = ?,
                   result_counts_json = ?, changed_count = ?, same_count = ?,
                   source_note = ?
               WHERE run_id = ?""",
            (
                SPREADSHEET_URL,
                batch_checked_at,
                json.dumps(dict(outcomes), ensure_ascii=False, sort_keys=True),
                comparisons.get("CHANGED", 0),
                comparisons.get("SAME", 0),
                source_note,
                RUN_ID,
            ),
        )
        connection.commit()

        null_results = connection.execute(
            """SELECT COUNT(*) FROM state_institute_website_checks
               WHERE http_check_result IS NULL"""
        ).fetchone()[0]
        imported = connection.execute(
            """SELECT COUNT(*) FROM state_institute_website_checks
               WHERE http_check_result IS NOT NULL AND checked_at_utc IS NOT NULL"""
        ).fetchone()[0]
        print(
            json.dumps(
                {
                    "database": str(args.database),
                    "rows_imported": imported,
                    "rows_without_http_result": null_results,
                    "result_counts": dict(outcomes),
                    "changed_count": comparisons.get("CHANGED", 0),
                    "same_count": comparisons.get("SAME", 0),
                    "checked_at_utc": batch_checked_at,
                    "spreadsheet_url": SPREADSHEET_URL,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
