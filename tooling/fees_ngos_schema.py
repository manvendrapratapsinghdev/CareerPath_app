#!/usr/bin/env python3
"""Create the fee, NGO and scholarship tables (docs/plans/DATA_EXPANSION_PLAN.md §4, Phase 1).

Adds, without changing any existing table:

* course_fees / institute_fees: official fees per academic year, with the
  source that states them. A fee without a source URL cannot be stored.
* ngos / ngo_programmes / ngo_programme_career_nodes: student-support NGOs
  (scholarships, free coaching, mentoring, skill training) and the career
  nodes their programmes help with. Organisation-level public facts only: no
  personal names, phone numbers or e-mail addresses.

The tables are created empty; batch loaders fill them. Safe to re-run: tables
are created only if missing.

Usage: python3 tooling/fees_ngos_schema.py [--database path]
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = REPO_ROOT / "assets/data/career_path.db"

# 'YYYY-YY', e.g. 2025-26.
_YEAR_CHECK = "CHECK (academic_year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]')"
_CONFIDENCE_CHECK = "CHECK (confidence IN ('high', 'medium', 'low'))"
_SOURCE_KIND_CHECK = (
    "CHECK (source_kind IN ('institute', 'regulator', 'state_fee_committee'))"
)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS course_fees (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  course_id INTEGER NOT NULL REFERENCES institute_courses(id) ON DELETE CASCADE,
  academic_year TEXT NOT NULL {_YEAR_CHECK},
  fee_type TEXT NOT NULL CHECK (fee_type IN
    ('tuition', 'programme_total', 'admission', 'exam', 'other')),
  amount_inr INTEGER NOT NULL CHECK (amount_inr >= 0),
  per TEXT NOT NULL CHECK (per IN ('year', 'term', 'semester', 'programme')),
  category TEXT NOT NULL DEFAULT 'all' CHECK (category IN
    ('all', 'general', 'obc', 'sc', 'st', 'ews', 'pwd', 'management', 'nri')),
  seat_type TEXT NOT NULL DEFAULT '',
  label TEXT NOT NULL DEFAULT '',        -- tells apart several fees of one type, e.g. 'registration'
  source_url TEXT NOT NULL CHECK (source_url <> ''),
  source_kind TEXT NOT NULL {_SOURCE_KIND_CHECK},
  verified_at TEXT NOT NULL,
  confidence TEXT NOT NULL {_CONFIDENCE_CHECK},
  notes TEXT,
  UNIQUE (course_id, academic_year, fee_type, category, seat_type, label)
);
CREATE INDEX IF NOT EXISTS idx_course_fees_course ON course_fees(course_id);

CREATE TABLE IF NOT EXISTS institute_fees (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  institute_id INTEGER NOT NULL REFERENCES institutes(id) ON DELETE CASCADE,
  academic_year TEXT NOT NULL {_YEAR_CHECK},
  fee_type TEXT NOT NULL CHECK (fee_type IN
    ('hostel', 'mess', 'caution_deposit', 'admission', 'other')),
  amount_inr INTEGER NOT NULL CHECK (amount_inr >= 0),
  per TEXT NOT NULL CHECK (per IN ('month', 'term', 'semester', 'year', 'one_time')),
  label TEXT NOT NULL DEFAULT '',        -- e.g. 'electricity and water', 'institute caution money'
  source_url TEXT NOT NULL CHECK (source_url <> ''),
  source_kind TEXT NOT NULL {_SOURCE_KIND_CHECK},
  verified_at TEXT NOT NULL,
  confidence TEXT NOT NULL {_CONFIDENCE_CHECK},
  notes TEXT,
  UNIQUE (institute_id, academic_year, fee_type, label)
);
CREATE INDEX IF NOT EXISTS idx_institute_fees_institute ON institute_fees(institute_id);

CREATE TABLE IF NOT EXISTS ngos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN
    ('scholarship', 'coaching', 'counselling', 'skill', 'mixed')),
  registration_id TEXT,                  -- NGO Darpan unique id
  website TEXT,
  states TEXT,                           -- comma-separated state names, NULL = national
  description TEXT,
  source_url TEXT NOT NULL CHECK (source_url <> ''),
  verified_at TEXT NOT NULL,
  confidence TEXT NOT NULL {_CONFIDENCE_CHECK}
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_ngos_registration
  ON ngos(registration_id) WHERE registration_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS ngo_programmes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ngo_id INTEGER NOT NULL REFERENCES ngos(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  type TEXT NOT NULL CHECK (type IN
    ('scholarship', 'free_coaching', 'mentoring', 'counselling', 'skill_training', 'other')),
  education_level TEXT,
  eligibility TEXT,
  benefit TEXT,
  amount_inr INTEGER CHECK (amount_inr IS NULL OR amount_inr >= 0),
  application_url TEXT,
  deadline_text TEXT,
  states TEXT,
  source_url TEXT NOT NULL CHECK (source_url <> ''),
  verified_at TEXT NOT NULL,
  UNIQUE (ngo_id, name)
);
CREATE INDEX IF NOT EXISTS idx_ngo_programmes_ngo ON ngo_programmes(ngo_id);

CREATE TABLE IF NOT EXISTS ngo_programme_career_nodes (
  programme_id INTEGER NOT NULL REFERENCES ngo_programmes(id) ON DELETE CASCADE,
  node_id INTEGER NOT NULL REFERENCES career_nodes(id) ON DELETE CASCADE,
  PRIMARY KEY (programme_id, node_id)
);
CREATE INDEX IF NOT EXISTS idx_ngo_programme_nodes_node
  ON ngo_programme_career_nodes(node_id);
"""

TABLES = (
    "course_fees",
    "institute_fees",
    "ngos",
    "ngo_programmes",
    "ngo_programme_career_nodes",
)


def apply(connection: sqlite3.Connection) -> list[str]:
    """Create the tables if missing; return the tables that were created."""
    existing = {
        row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    connection.executescript(SCHEMA)
    return [table for table in TABLES if table not in existing]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    connection = sqlite3.connect(args.database)
    connection.execute("PRAGMA foreign_keys = ON")
    with connection:
        created = apply(connection)
    connection.close()
    print(f"created: {', '.join(created)}" if created else "nothing to create")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
