# State research JSON contract

The handoff file is a research snapshot for one state. It keeps the official discovery record and the independently validated worker result together. It is not an SQLite dump and must not be passed directly to the database importer.

## Shape

```json
{
  "metadata": {
    "schema_version": 1,
    "state": "Gujarat",
    "generated_on": "YYYY-MM-DD",
    "run_id": "gujarat-wave-01",
    "source_database_sha256": "...",
    "source_inventory_sha256": "...",
    "source_database_user_version": 8,
    "discovery_scope": "...",
    "discovery_source_home": "https://official.example.gov.in/",
    "discovery_sources": [
      {"name": "state directory", "url": "https://official.example.gov.in/list", "candidate_count": 0}
    ],
    "coverage_note": "...",
    "location_unconfirmed_lead_count": 0,
    "candidate_count": 0,
    "verified_count": 0,
    "manual_review_count": 0,
    "remove_candidate_count": 0,
    "pending_count": 0,
    "database_imported": false
  },
  "institutions": [
    {
      "id": "stable-source-list-slug",
      "status": "verified",
      "discovery_record": {},
      "verification": {}
    }
  ]
}
```

The packager fills metadata and one institution item for every inventory record. `discovery_record` is the full normalized inventory row: official-list name/city/state, government listing URLs, type/categories, official discovery rankings if any, and database-match notes. `verification` is the raw result validated against `tooling/college_agents/agent_result.schema.json`; it contains official-site evidence, district and course data, career-path mappings, optional `course_fees` and `institute_fees`, agent notes, and the verification outcome. A missing result is represented by `verification: null` and `status: "pending"`. The packager refuses to overwrite an existing output by default; retain versioned JSON exports for auditability.

## Status and evidence meanings

- `verified`: the existing validator accepted the government listing, official website, verified district, and complete official catalogue. Every course row has its own official URL. Optional fields left null or empty were not found in an allowed source.
- `manual_review`: evidence is incomplete or the identity/catalogue needs a person to resolve. Keep the record and its evidence in the JSON; do not use it for database import.
- `remove_candidate`: focused search and authoritative-source checks did not establish an eligible institution. Keep the search evidence for audit; do not import it.
- `pending`: no valid worker result is present yet. Resume the same run before calling the state export complete.

The inventory's `nirf_city` is a **discovery** value. Use the worker's official location evidence and district result to decide whether it is confirmed or needs review. Do not silently overwrite one with the other. `government_listing_sources` establish candidate provenance; `verification_sources` and each course's `official_course_url` establish the specific facts.

## Database correspondence

| JSON field | Current CareerPath destination or use |
|---|---|
| `discovery_record.nirf_name`, `nirf_city`, `state`, `institution_type` | `institutes.name`, `city`, `state`, `institution_type` after review |
| `verification.district`, `official_website`, `description` | `institutes.district`, `website`, `description` |
| `discovery_record.participating_categories`, `rankings` | `institute_categories`, `institute_rankings` when sourced and current |
| `verification.courses` | `institute_courses` |
| `verification.courses[].career_path_mappings` | `course_career_nodes` and derived `node_institutes` |
| `verification.course_fees`, `institute_fees` | Fee tables are not in the current packaged database; preserve these rows for a later schema/import step |
| `verification.verification_sources`, listing sources, course URLs | provenance for review and future export; do not discard |

The current worker result models the institution's verified district and location evidence, while the inventory carries the listed city/state. Do not infer a street-level campus record or multi-campus `campuses` rows from this snapshot. Add those through an explicitly designed data/import step if needed.

## Completion check

Before calling the file complete, require `pending_count == 0`, inspect the source coverage note, and ensure all `verified` worker results passed the repository validator. Keep manual-review and removal records in the JSON. The packager reads the SQLite asset and checks its SHA-256 before and after packaging; it never writes to the database.
