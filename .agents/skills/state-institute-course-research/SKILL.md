---
name: state-institute-course-research
description: Research Indian state institutes, official course catalogues, locations, and published fees using CareerPath's state-agnostic college-verification pipeline. Use when a state name is supplied for a new state data JSON; never import into SQLite.
---

# State Institute Course Research

Use this skill when the user gives one or more Indian state or union-territory names and wants CareerPath institute/course data researched. Treat the named state as the run parameter. For several states, create a separate inventory, run, and JSON for each. If no state is named, ask which one.

## Non-negotiable boundary

- Reuse the repository's state-agnostic verification pipeline and its existing strict evidence rules. Read `tooling/COLLEGE_AGENT_WORKFLOW.md`, `tooling/college_agents/worker_prompt.md`, `tooling/college_agents/agent_result.schema.json`, and `docs/research/DATA_STATEMENT.md` before preparing a run.
- Use web search to discover official state and regulator sources, then open the source pages themselves. Search snippets and non-official directories are leads only.
- Each assigned institution must be independently checked against its government or regulator listing and its own official website. Verify the institution identity, state/city/district, official site, and current course catalogue. Capture only fees stated by official institutions, regulators, or state fee committees. Leave unknown facts empty and ambiguous cases in `manual_review`.
- Keep the complete discovery inventory, verification evidence, fees, and outcomes in JSON. Preserve `verified`, `manual_review`, `remove_candidate`, and not-yet-processed candidates in the handoff file so coverage gaps remain visible.
- This skill is research and JSON export only. Never invoke an importer, `--apply`, or any command that edits `assets/data/career_path.db`.

## Workflow

1. **Read the current contract.** Inspect the current database hash and `PRAGMA user_version` read-only. Query existing institutes in the requested state and look for matching names/source IDs in prior state inventories. Record exact matches in each inventory item's `existing_database_records`; flag uncertain matches for review. Do not treat existing unverified location or course facts as evidence.

2. **Build state coverage from authorized directories.** Search for the state higher-education department, technical-education directorate/board, university and college directories, admission/counselling authorities, and relevant professional regulators. Use central registries such as AISHE, UGC, and AICTE where their scope applies. Use NIRF participant lists as supplemental discovery only; they are not a census. Read [source policy](references/source-policy.md) for the authority order and evidence requirements. Record every source URL, its scope, and the date checked. Report what the sources do not cover; do not call a partial directory exhaustive.

3. **Normalize candidates.** Prepare a source-list JSON containing the official name, listed city, state, institution type/category, and the exact government/regulator listing URL(s) for each candidate. Preserve source-listed campus names and addresses, especially when one institution appears at multiple campuses. Confirm a missing city from an official source before adding the candidate. Deduplicate by regulator/source identifier first, then normalized name plus city; retain plausible duplicates for manual review. Use the repository helper:

   ```bash
   python3 tooling/prepare_state_inventory.py \
     --state "STATE NAME" \
     --source-list research/state_data/STATE_SLUG/source_list.json \
     --source-url "OFFICIAL SOURCE URL" \
     --output research/state_data/STATE_SLUG/inventory.json
   ```

   Preserve the source list and inventory as resumable JSON checkpoints. If a destination already exists, inspect it and use a new versioned path rather than silently replacing it. Do not set a 200-candidate ceiling: include all candidates covered by the selected official directories unless the user explicitly narrows the scope.

4. **Assign bounded verification batches.** Use batches of five institutions by default, up to ten when useful. Compute `batch_count = ceil(pending_candidates / batch_size)` and set `--candidate-limit 0` to remove the manifest helper's default 200-candidate cap. First create the manifest, then dry-run the master and confirm its assignment count equals the full pending inventory count:

   ```bash
   python3 tooling/prepare_college_agent_manifest.py \
     --inventory research/state_data/STATE_SLUG/inventory.json \
     --candidate-limit 0 --batch-count BATCH_COUNT --batch-size 5 \
     --output research/state_data/STATE_SLUG/manifest-STATE_SLUG-wave-01.json

   python3 tooling/run_college_master.py \
     --inventory research/state_data/STATE_SLUG/inventory.json \
     --manifest research/state_data/STATE_SLUG/manifest-STATE_SLUG-wave-01.json \
     --run-id STATE_SLUG-wave-01 \
     --batch-parallelism 1 --agent-parallelism 5 --dry-run
   ```

   After the dry run confirms full coverage, run the same master command without `--dry-run`. This runs isolated agents under the existing worker prompt/schema, at most five at a time, and writes each result to `research/agent_runs/<run-id>/results/`. Reuse the same run ID to resume only when the inventory and manifest hashes are unchanged; use a new run ID for changed inputs. Do not use `--force` unless replacing the results is intentional. If the Codex CLI runner is unavailable but collaboration subagents are available, delegate the same official-site prompt/schema in waves of five, never more than ten institutions per wave, and save each JSON result separately.

5. **Package one state JSON.** Do not use `collect_college_agent_results.py` as the final export: it intentionally omits optional fee arrays and skips non-verified outcomes. Use the packaging helper to preserve the entire inventory, every raw validated result, and all `course_fees`/`institute_fees`:

   ```bash
   python3 .agents/skills/state-institute-course-research/scripts/package_state_research.py \
     --inventory research/state_data/STATE_SLUG/inventory.json \
     --run-dir research/agent_runs/STATE_SLUG-wave-01 \
     --database assets/data/career_path.db \
     --output research/state_data/STATE_SLUG/state_data-STATE_SLUG-wave-01.json
   ```

   Read [the JSON contract](references/state-json-contract.md) before delivery. The packager validates completed worker results with the repository's validator, keeps pending/manual/removal outcomes, records the inventory and base database hashes, and confirms the database hash did not change. This default command writes a checkpoint even when candidates are pending. Add `--require-complete` only for a final export that must have zero pending candidates. It refuses to overwrite an existing output unless `--force` is explicitly supplied; preserve prior exports and use a new versioned filename by default.

6. **Report coverage honestly.** Summarize the state, source directories checked, candidates discovered, verified/manual-review/remove/pending counts, and output JSON path. State whether official source coverage appears complete for the declared scope; distinguish verified courses from candidate institutions. Do not claim the app database has been updated.

## Default scope

Unless the user narrows it, cover post-secondary institutions relevant to CareerPath, including universities/colleges, technical institutes and polytechnics, medical/dental/nursing/pharmacy, law, agriculture, teacher education, architecture/design, and recognized skill/vocational institutions where official directories are available. Do not treat school-board examination subjects as institute courses. Capture fees only when the existing worker schema supports a clearly sourced fee row; no estimates or third-party fee listings.
