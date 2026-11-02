# Data expansion plan — colleges, courses, fees, NGOs & scholarships, exportable dataset

> **Status:** approved 2026-11-02, nothing implemented yet.
> **Companion to:** `docs/plans/INSTITUTION_HIERARCHY_PLAN.md` (institute waves A–J). This plan adds what that plan
> does not cover: fees, student-support NGOs and scholarships, fuller course data, and an exportable dataset.
> **Baseline:** `tooling/audit_database.py` report `research/audit/db_audit_2026-11-02.md` (branch `chore/database-audit`).

## 1. Decisions (confirmed 2026-11-02)

| # | Question | Decision |
|---|---|---|
| 1 | What does "NGO" mean? | **Student-support NGOs**: scholarship foundations, free coaching, mentoring/counselling, skill training. A new entity. Trust-run colleges stay normal institutes with `ownership = trust`. |
| 2 | Fee sourcing | **Official sources only**: the institution's own fee page/prospectus, or a regulator / state fee committee. No Shiksha/Careers360-style estimates. Gaps stay blank. |
| 3 | First scope | **Both tracks in parallel**: Track A (new institutes by state) and Track B (enrichment: fees, eligibility, scholarships/NGOs). |
| 4 | Storage | **Bundled SQLite DB plus an exportable dataset** (versioned CSV/JSON with source URLs). |

## 2. What the DB has and lacks today (audit 2026-11-02)

- Has: 951 institutes, 8,376 courses (researched states only; 711 institutes have no courses), 576 NIRF ranking rows.
- Lacks: no fee, NGO, scholarship, seat-intake or hostel tables. `institute_accreditations` is empty. 63% of
  `institute_courses.eligibility` is NULL.
- Why: `tooling/college_agents/worker_prompt.md` rule 7 leaves duration and eligibility null "for scalability".
- Audit findings to clear first: 193 courses with no career-node mapping; 3 families over their `national_count`
  (Central universities 51/50, State agricultural universities 56/52, State law universities 6/5); 9 non-family
  institutes with no state; 695 institutes with a state but no campus record.

## 3. Patterns to mirror

| Category | Source | Pattern |
|---|---|---|
| Collection | `tooling/COLLEGE_AGENT_WORKFLOW.md`, `college_agents/worker_prompt.md` | Isolated, resumable agent workers; workers never write the shared DB; collect → merge preview → `--apply`. |
| Evidence | `institute_verifications`, `institute_classification` | Every fact carries `source_url`, `verified_at`, `confidence`. |
| Batches | `tooling/load_family_batch.py`, `research/batches/*.json` | One batch = one transaction = one commit. |
| Tests | `tooling/tests/`, `test/support/taxonomy_db.dart` | Python `unittest` for tooling; in-memory sqflite DB for services. |
| App | `CLAUDE.md` | Models need `fromJson`/`toJson` + parser tests; new services need tests; manual DI in `main.dart`; no new state management. |

## 4. Phases

### Phase 0 — Foundations (one commit each)
- **T0.1** Clear the audit findings that block expansion (see §2).
- **T0.2** Schema design and DB additions (Phase 1), with matching `LocalDatabase` queries.
- **T0.3** Extend `tooling/audit_database.py` with fee and NGO checks, so every later batch is audited.

### Phase 1 — Schema additions (additive; existing tables unchanged)
```sql
course_fees (id, course_id → institute_courses, academic_year, fee_type
             [tuition|programme_total|admission|exam|other], amount_inr, per [year|semester|programme],
             category [general|obc|sc|st|ews|pwd|management|nri|all], seat_type,
             source_url NOT NULL, source_kind [institute|regulator|state_fee_committee],
             verified_at, confidence, notes)
institute_fees (…hostel, mess, caution deposit; same evidence columns)
institute_seats (course_id, academic_year, intake, source_url, verified_at)      -- optional, Phase 4
ngos (id, slug, name, kind [scholarship|coaching|counselling|skill|mixed], registration_id,
      website, states, description, source_url, verified_at, confidence)
ngo_programmes (id, ngo_id, name, type, education_level, eligibility, benefit, amount_inr,
                application_url, deadline_text, states, source_url, verified_at)
ngo_programme_career_nodes (programme_id, node_id)
```
- **Privacy:** NGO rows hold organisation-level public facts only (name, official URL, programme details). No
  personal names, phone numbers or emails.
- Amounts are INR integers; `academic_year` is always stored.

### Phase 2 — Track A: institutes and courses (Waves D–H of the hierarchy plan)
- Continue D2 (state technical universities), D4 (health/AYUSH universities), D5 (state universities, state by state).
  Rajasthan, MP and UP first, then states by size.
- **Course gap:** official-site course verification for the 711 institutes with no courses, before new states.
- Each batch is one JSON in `research/batches/`, loaded with `load_family_batch.py`, committed alone.
- **Worker changes:** extend `worker_prompt.md` and `agent_result.schema.json` to capture duration and eligibility when
  the official catalogue states them, and to emit fee rows with a source URL.

### Phase 3 — Track B: enrichment (alongside Phase 2)
1. **Fees:** an official fee-page worker per institute. Order: government/aided → regulator-notified fees (state fee
   committees for medical, engineering, law) → private.
2. **Eligibility and duration:** fill the NULL eligibility from official pages only.
3. **Scholarships and NGOs:** seed `ngos` from the NGO Darpan registry (NITI Aayog), keeping its unique ID as
   `registration_id`; seed government schemes from the National Scholarship Portal. Verify each organisation's official
   site, then map programmes to career nodes.
4. **Accreditation:** populate `institute_accreditations` from NAAC and NBA official lists.

### Phase 4 — Optional, after the above lands
Seat intake, entrance exams per course, application deadlines, hostel availability. Placements and cut-offs are
excluded: there is no reliable official source at scale.

### Phase 5 — Exportable dataset
- `tooling/export_dataset.py` writes `dataset/career_path_<version>/*.csv` and `*.json` (institutes, courses, fees, NGOs,
  programmes, sources) plus `manifest.json` (counts, SHA-256, DB version).
- Every row carries its source URL; rows below the confidence threshold are excluded.
- `dataset/README.md` documents the schema, as-of dates and source terms.

### Phase 6 — App support (one commit each)
- `CourseFee`, `Ngo`, `NgoProgramme` models with `fromJson`/`toJson` + parser tests.
- `FeeService`, `NgoService`, `ScholarshipService` with tests; manual DI in `main.dart`.
- UI: fee range with "as of year" on course/institute cards; NGO and scholarship list under career nodes; fee filter on
  the ladder.
- AI grounding: include fees and NGOs in typed chat and voice grounding, with a `COVERAGE` note when data is missing so
  the model never invents numbers.
- Update `docs/context/VOICE_AGENT_CONTEXT.md` (§8 schema, counts, services/tools) in the same commit; bump
  `pubspec.yaml` per release.

## 5. Validation per batch
```bash
python3 tooling/audit_database.py          # no new integrity/FK findings; fee/NGO checks pass
python3 -m pytest tooling/tests -q
flutter analyze && flutter test            # zero warnings; all tests pass
```
Each batch also hash-checks that nothing outside its scope changed.

## 6. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| Fees change yearly, so stored numbers go stale | High | Store `academic_year`; the app shows "as of 2025-26" and never an undated fee. |
| Official sites rarely publish fees in parseable form (PDFs, scans) | High | Leave blank when not explicit; the app says "fee not listed" rather than guessing. |
| Agent cost and time (thousands of colleges × courses) | High | Batches of 5–10, resumable runs, government institutes first, hard caps per state. |
| Wrong or fake NGO or scholarship | Medium | Require an NGO Darpan ID, an official site and an official programme page; else `manual_review`, never imported. |
| Scraping terms and copyright | Medium | Store facts only, never copied brochure text; keep `source_url` per row; respect robots.txt; review dataset licence terms before export. |
| Personal data in NGO records | Low | Organisation-level public fields only. |
| DB size growth (currently 6.7 MB) | Medium | Track size per release; fees are small integers (est. ~1 MB). |
| Concurrent sessions share this checkout | Medium | Re-check `git status` before each commit; work in its own branch. |

## 7. Complexity: Large
Multi-month, mostly data work. The `CLAUDE.md` pipeline (spec → tasks → review/QA gates → one commit per task) applies.

**Suggested first slice:** T0.1–T0.3, the Phase 1 schema, and one fee pilot batch (Rajasthan government medical
colleges, about 20 institutes).

## 8. Assumptions to revisit
- "Store for there" was read as: keep everything in the bundled DB and also export it. A hosted API or shared database
  for other apps would be a different design.
- The export folder lives in the repo under `dataset/`; if it grows large, move it to a release artifact.
