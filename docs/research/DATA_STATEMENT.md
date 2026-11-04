# CareerPath dataset: data statement

A datasheet for `assets/data/career_path.db`. Counts were recomputed on 2026-11-04 for the snapshot below (SHA-256 `4dfe91db…`,
the database the paper's results use). The first snapshot, `070970c4…` (2026-11-02), had 951 institutes and 8,376 courses; two data
commits on 2026-11-03 changed the counts. Facts are from queries run on those days; known
problems are listed, not hidden. For a versioned CSV + JSON export with a manifest use `tooling/export_dataset.py`.

## Snapshot

| | |
|---|---|
| File | `assets/data/career_path.db` (SQLite, opened read-only by the app) |
| SHA-256 | `4dfe91db2672445126715dbd9ee77c3e5624befcbe819e8ebad5ebbca807a786` (earlier snapshot: `070970c4f2787203ff4d2463fca659fa91cc15abf288caf2bd15e6a03e90b033`) |
| App version | 1.5.0+19; see `pubspec.yaml` (the DB is replaced on every app start from the asset) |
| Date | counted 2026-11-04 |

Record the hash and date next to every result that uses the data. Re-run `python3 tooling/audit_database.py` and
`python3 tooling/build_eval_set.py` after any data release.

## Motivation

Built to let students without access to counsellors browse career paths and find the colleges, books and job sectors
attached to them, offline, in a mobile app (see the M.Tech report and `PROJECT_PROPOSAL.md`).

## Composition

| Content | Count |
|---|---|
| Streams / career nodes (275 leaves, 17 roots) | 3 / 380 |
| Books / job sectors | 1,111 / 476 |
| Institutes | 950 |
| Institute courses | 8,274 |
| NIRF 2025 ranking rows | 574 |
| Institutes classified into a group / family taxonomy | 707 |
| Career-node ↔ book / institute / job-sector links | 2,751 / 6,184 / 1,375 |

The database also holds taxonomy, location and domain-tier tables (see `docs/context/VOICE_AGENT_CONTEXT.md` §8). No table
holds personal data: rows describe organisations, courses and books. Fee and NGO tables exist in code but are not in the
shipped asset yet (`docs/plans/DATA_EXPANSION_PLAN.md`); NGO rows are organisation-level only.

## How it was collected

- **Career tree, books, job sectors, original institute list:** the original curated import (first commit, March 2026); no
  per-row source is recorded. *Author to complete: how this content was compiled and by whom.*
- **Institutes and courses in Rajasthan, Madhya Pradesh and Uttar Pradesh (239 institutes with a research `source_id`):**
  discovered from NIRF and state lists, then verified and catalogued from each institution's official website by isolated LLM
  agent workers (`tooling/COLLEGE_AGENT_WORKFLOW.md`), merged by scripted import. Every course carries its official URL.
- **Taxonomy (group, family, ownership, tier):** loaded in batches from official lists (UGC, ICAR, NMC, NCHMCT, Acts of
  Parliament; `research/official_lists/`), with `source_url`, `confidence` (626 high, 81 medium) and `verified_at`.
- **Rankings:** NIRF 2025 snapshot (`tooling/nirf_rankings.py`).
- **Spelling and state fixes:** `tooling/fix_data_spellings.py`, `tooling/fill_institute_states.py` run after each import.

## Verification status (what is and is not known)

- **Measured accuracy of the agent-verified rows is unknown.** A person-checked sample has been drawn but not yet filled in:
  `research/eval/verification/` (100 institutes, 100 courses, 100 links). Until `python3 tooling/verification_sample.py score`
  reports precision, describe these rows as "agent-verified against official sources", never as "accurate".
- **Career-node ↔ institute links (6,184) have no source or confidence column.** By institute provenance: 4,254 (69%) link to
  agent-researched institutes (all in the three states), 1,563 to later-classified legacy institutes, 367 to unclassified
  legacy ones. Treat them as curated suggestions.
- Resource lists per career are capped (up to 5 job sectors, about 10 books), which reflects curation quotas.

## Known problems (from `research/eval/` and `research/audit/db_audit_2026-11-02.md`)

- Coverage is deep in three states and shallow elsewhere: 239 of 950 institutes have courses (Rajasthan 121, Madhya Pradesh 71, Uttar Pradesh 47).
- Only 230 institutes have a campus/place record (Rajasthan 117, Madhya Pradesh 70, Uttar Pradesh 43); 695 institutes with a state have none (720 have none at all). Before 2026-11-03 the app's
  place search used only campus records and said "no institutes in Mumbai yet" although 61 Mumbai institutes are listed.
  It now falls back to the stored city/state text of those institutes and labels the location "not reviewed"
  (`docs/research/EVALUATION_RESULTS.md` §3). Those stored locations are from the original import and unchecked.
- 95 institutes have neither a research `source_id` nor an `institution_type_source_url`; 93 have no `institution_type`; `institute_accreditations` is empty (no NAAC grades).
- 190 courses map to no career node; `level`, `mode` and `relation` are free text spelled several ways.
- Some source websites keep spelling errors that the build corrects (`tooling/fix_data_spellings.py`).

## Uses and limits

Fit for: exploring careers and listed institutes in the three covered states, offline. Not fit for: admission, fee,
cut-off or salary decisions (none are stored); nationwide institute coverage; treating a ranking as a quality score.
NIRF 2025 is a dated snapshot.

## Maintenance and licence

Maintainer: the project author. Updates ship by replacing the asset and bumping the app version. **No licence has been
chosen yet** for the code or the data; decide one (for example a permissive code licence plus a separate data licence)
before publishing the dataset, and check that the source terms of the official lists allow redistribution.
