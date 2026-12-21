#!/usr/bin/env python3
"""Package validated state-worker results with their discovery inventory.

This creates a reviewable JSON handoff only. It never opens the bundled
SQLite database for writing and refuses to overwrite that database path.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[4]
TOOLING_DIR = REPO_ROOT / "tooling"
if str(TOOLING_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLING_DIR))

from college_agents.common import validate_agent_result  # noqa: E402


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def database_user_version(path: Path) -> int:
    uri = f"{path.resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        return int(connection.execute("PRAGMA user_version").fetchone()[0])
    finally:
        connection.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--database", type=Path, default=REPO_ROOT / "assets/data/career_path.db")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="Do not write output while any inventory candidate lacks a result.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing JSON output file.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    inventory_path = args.inventory.resolve()
    run_dir = args.run_dir.resolve()
    database_path = args.database.resolve()
    output_path = args.output.resolve()

    if output_path == database_path:
        raise SystemExit("Output path must be a JSON path, not the SQLite database")
    if output_path.suffix.casefold() != ".json":
        raise SystemExit("Output path must end in .json")
    if output_path.exists() and not args.force:
        raise SystemExit(
            f"{output_path} already exists; choose a new versioned output path "
            "or pass --force when replacement is intentional"
        )
    if not database_path.is_file():
        raise SystemExit(f"Database not found: {database_path}")
    if not inventory_path.is_file():
        raise SystemExit(f"Inventory not found: {inventory_path}")

    inventory = load_json(inventory_path)
    candidates = inventory.get("institutions")
    if not isinstance(candidates, list) or not candidates:
        raise SystemExit("Inventory must contain a non-empty institutions array")
    candidate_by_id: dict[str, dict[str, Any]] = {}
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            raise SystemExit(f"institutions[{index}] must be an object")
        candidate_id = candidate.get("id")
        if not isinstance(candidate_id, str) or not candidate_id:
            raise SystemExit(f"institutions[{index}].id must be a non-empty string")
        if candidate_id in candidate_by_id:
            raise SystemExit(f"Duplicate inventory id: {candidate_id}")
        candidate_by_id[candidate_id] = candidate

    results_dir = run_dir / "results"
    if not results_dir.is_dir():
        raise SystemExit(f"Results directory not found: {results_dir}")

    base_hash = sha256_file(database_path)
    result_by_id: dict[str, dict[str, Any]] = {}
    for result_path in sorted(results_dir.glob("*.json")):
        if result_path.name.endswith(".invalid.json"):
            continue
        result = load_json(result_path)
        institution_id = result.get("institution_id")
        if not isinstance(institution_id, str) or not institution_id:
            raise SystemExit(f"{result_path}: missing institution_id")
        if institution_id not in candidate_by_id:
            raise SystemExit(f"{result_path}: id is not in the state inventory: {institution_id}")
        if institution_id in result_by_id:
            raise SystemExit(f"Duplicate result for institution: {institution_id}")
        errors = validate_agent_result(
            result,
            institution_id,
            inventory_path=inventory_path,
            database_path=database_path,
        )
        if errors:
            details = "\n- ".join(errors)
            raise SystemExit(f"{result_path} failed repository validation:\n- {details}")
        result_by_id[institution_id] = result

    if sha256_file(database_path) != base_hash:
        raise SystemExit("Database hash changed while packaging; refusing to write JSON")

    missing_ids = sorted(set(candidate_by_id) - set(result_by_id))
    if args.require_complete and missing_ids:
        preview = ", ".join(missing_ids[:12])
        suffix = " …" if len(missing_ids) > 12 else ""
        raise SystemExit(
            f"{len(missing_ids)} candidates have no result: {preview}{suffix}. "
            "Resume the same agent run or omit --require-complete for a checkpoint."
        )

    institutions = []
    counts: Counter[str] = Counter()
    for institution_id, discovery_record in candidate_by_id.items():
        verification = result_by_id.get(institution_id)
        status = (
            verification["verification_outcome"]
            if verification is not None
            else "pending"
        )
        counts[status] += 1
        institutions.append(
            {
                "id": institution_id,
                "status": status,
                "discovery_record": discovery_record,
                # Keep the raw validated result intact so official evidence,
                # per-course URLs, mappings, and optional fee arrays survive.
                "verification": verification,
            }
        )

    metadata = inventory.get("metadata", {})
    payload = {
        "metadata": {
            "schema_version": 1,
            "state": metadata.get("state"),
            "generated_on": dt.date.today().isoformat(),
            "run_id": run_dir.name,
            "source_database_sha256": base_hash,
            "source_inventory_sha256": sha256_file(inventory_path),
            "source_database_user_version": database_user_version(database_path),
            "discovery_scope": metadata.get("scope"),
            "discovery_source_home": metadata.get("source_home"),
            "discovery_sources": metadata.get("discovery_sources", []),
            "coverage_note": metadata.get("coverage_note"),
            "location_unconfirmed_lead_count": metadata.get(
                "location_unconfirmed_lead_count", 0
            ),
            "candidate_count": len(candidate_by_id),
            "verified_count": counts["verified"],
            "manual_review_count": counts["manual_review"],
            "remove_candidate_count": counts["remove_candidate"],
            "pending_count": counts["pending"],
            "database_imported": False,
        },
        "institutions": institutions,
    }

    if sha256_file(database_path) != base_hash:
        raise SystemExit("Database hash changed before JSON write; refusing to write output")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(output_path)
    print(
        f"Wrote {len(institutions)} records to {output_path} "
        f"(verified={counts['verified']}, manual_review={counts['manual_review']}, "
        f"remove_candidate={counts['remove_candidate']}, pending={counts['pending']}); "
        f"database SHA-256 unchanged: {base_hash}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
