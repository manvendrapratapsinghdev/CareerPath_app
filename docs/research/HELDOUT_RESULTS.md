# Held-out evaluation (2026-11-03)

The place-filter fix was developed against the 198-question development set, so its gain (0.671 → 0.961) was an
upper bound (`EVALUATION_RESULTS.md` §7). This document is the test on questions the fix never saw.

## Protocol (fixed before scoring)

- **Set:** `research/eval/heldout/questions.json`, 183 questions, built by `tooling/build_heldout_set.py` (seed 20261104).
  It excludes every career, institute, city and state named in any development question (checked by substring and by test),
  uses different phrasings, and adds 27 new hand-written Hinglish, abbreviation and misspelling queries resolved to exact
  database names. Gold labels come from SQL or hand-written intent, never from retriever output.
- **Code under test:** commit `2108e87` (frozen; recorded in the set's `meta.frozen_commit`). No `lib/` change between
  building the set and scoring it.
- **Database:** SHA-256 `4dfe91db2672…`.
- **Scored once.** Command: `EVAL_QUESTIONS=research/eval/heldout/questions.json EVAL_OUT=… flutter test test/eval/retrieval_eval_test.dart`.
  Results: `research/eval/heldout/results/retrieval_heldout_2026-11-03.{json,md}`.
- **Not done:** the code was not changed and re-scored against this set. A change made after seeing it would turn it into a
  development set; any fix must be scored on a new, fresh set.

## Result

| Full pipeline | Development set | Held-out set |
|---|---|---|
| Gold questions | 155 | 160 |
| Found a gold record (95% Wilson CI) | 0.968 (0.927–0.986) | **0.844 (0.780–0.892)** |
| hit@1 / MRR | 0.897 / 0.921 | 0.787 / 0.807 |
| Questions citing an institute outside the asked place | 0 of 50 | 0 of 51 |
| Money figure in context for fee / cut-off / salary questions | 0 of 15 | 0 of 15 |

The gap (about 12 points) is the cost of tuning on the development set. The place rule held: **no off-place institute was
cited**, so the fix did not trade precision for recall on new questions either.

| Category (held-out, full pipeline) | n | Hit |
|---|---|---|
| Career by name / misspelled | 25 / 20 | 25 / 20 (1.00 / 1.00) |
| Books | 15 | 15 (1.00) |
| Course in a place | 20 | 19 (0.95) |
| Hand-written Hinglish, abbreviation, misspelling | 27 | 23 (0.85) |
| Institute by name | 20 | 12 (0.60) |
| NIRF rank | 10 | 6 (0.60) |
| Colleges in a city | 15 | 11 (0.73) |
| Colleges in a state | 8 | 4 (0.50) |

Normalisation ablation on the held-out set: abbreviation questions 11/12 with aliases against 4/12 without (hit rate 0.917 vs 0.333);
misspelled questions 23/23 with spelling correction against 21/23 without. These repeat the development-set direction.

## Post-hoc diagnosis (read-only; written after scoring, not used to change the code)

The misses cluster on **phrasing**, not on place or topic:

| Phrasing (held-out) | Hit |
|---|---|
| "list of institutes in X" | 5 / 5 |
| "X me college" | 5 / 5 |
| "X ke college" | 4 / 4 |
| "which colleges are there in X" | **1 / 5** |
| "universities in X" | **0 / 4** |
| "X details" | 3 / 7 |
| "is X a good institute" | 3 / 6 |
| "X NIRF ranking" | 6 / 10 |

Cause, confirmed in the code (`lib/services/institute_catalog_service.dart`, `_stopWords`, and `searchFillerWords` in
`search_aliases.dart`): the words *there*, *universities*, *details*, *good*, *ranking* and *nirf* are in neither list, while *me*, *where*, *is* and *ke*
are. The place fallback (`find`, second pass) lists nothing when a query word is left over that no record matches, and then
reports "CareerPath lists N institutes in X, but none offer what was asked". So a harmless leftover word turns a correct place
match into a false "none offer". The development set used one template ("colleges in X"), so this never showed. A second
cluster is institutes asked for by an abbreviation the alias table lacks ("dtu delhi") or whose name contains a place word
("Nagaland University", "Pondicherry University"), which the place filter treats as a place question.

## What this means for the paper

1. Report **0.844 (0.780–0.892)** as the generalisation estimate and 0.968 as the development-set figure, never the latter alone.
2. The defect is a missing-words problem in two lists plus an over-strict fallback rule, and is cheap to fix, but fixing it now
   spends this set. The clean route is: fix, write a *second* fresh held-out set with new templates, score once, and report all
   three numbers (development, first held-out, second held-out).
3. Retrieval phrasing robustness (templates, filler words, generic nouns) is itself a finding: the question set should vary
   phrasing within each category from the start.

## Caveats

- 160 gold questions: the interval is about ±6 points; per-category and per-phrasing counts (4 to 20) support direction, not size.
- The hand-written questions were written by the same author as the system; a second writer would be stronger.
- Keyword retrieval on raw question text only (see `EVALUATION_RESULTS.md` scope); the app's model-side keyword extraction may
  remove filler words before retrieval, so the end-to-end effect of this defect is unmeasured.
