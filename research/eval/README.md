# CareerPath evaluation kit

Reproducible evaluation of the grounded retrieval pipeline and the data behind it. Findings are written up in
`docs/research/EVALUATION_RESULTS.md`; the dataset is described in `docs/research/DATA_STATEMENT.md`.

## What is here

| Path | What it is |
|---|---|
| `questions.json` | 198 labelled questions (11 categories) with gold rules; built from the database with a fixed seed |
| `results/retrieval_2026-11-03.{json,md}` | per-question records and the summary report of the offline retrieval ablation (current code) |
| `results/retrieval_2026-11-03_before_fix.{json,md}` | the same questions and scoring on the code before the place-filter fix (commit `ecf1685`), for the before/after comparison |
| `results/contexts_2026-11-03.json` | the retrieved context for every question (input for the Gemini run; regenerable, about 1.3 MB) |
| `leaf_coverage_2026-11-02.md` | whether "every leaf has books, institutes and job sectors" is real coverage |
| `verification/{institutes,courses,links}.csv` | blank sheets for a person to verify 100 rows each |
| `gemini/` | created by the Gemini run (answers, blind rating sheet, key) |

Tools (all under `tooling/`, tested in `tooling/tests/`): `build_eval_set.py`, `summarize_eval.py`, `leaf_coverage.py`,
`verification_sample.py`, `eval_gemini_ablation.py`. The Dart harness is `test/eval/retrieval_eval_test.dart`.

## Reproduce the offline results (no network, no key)

```bash
python3 tooling/build_eval_set.py --as-of 2026-11-02
EVAL_OUT=research/eval/results/retrieval_2026-11-03.json \
  EVAL_CONTEXT_OUT=research/eval/results/contexts_2026-11-03.json \
  flutter test test/eval/retrieval_eval_test.dart
python3 tooling/summarize_eval.py research/eval/results/retrieval_2026-11-03.json \
  --out research/eval/results/retrieval_2026-11-03.md
python3 tooling/leaf_coverage.py
```

To reproduce the *before* numbers, check out commit `ecf1685` in a separate worktree, copy `test/eval/` and
`research/eval/questions.json` into it, and run the same `flutter test` command there with a different `EVAL_OUT`.

Source ids: a ranked institute is cited as `institute:<id>:<nirf year>`; the harness scores on the bare `institute:<id>`.

The question set and every score are deterministic for a given database. After any data release, re-run all of it and
keep the database SHA-256 (printed in the question set's `meta`) next to the numbers.

When only the answers are out of date, keep the questions and refresh them into a new file. Earlier scores keep the
question file and database they were measured with:

```bash
python3 tooling/refresh_eval_gold.py research/eval/questions.json --out research/eval/questions_<date>_db<sha>.json
```

**2026-12-24, database `3f374ace`** (keyword grounding, full pipeline): hit rate 0.987 on the main set (158 questions with
an answer) and 0.926 on the held-out set (162). Every place question cites only institutes in that place. Six of the 13
"no matching course here" questions cite a related institute in the right state, together with the coverage note; none
did on database `4dfe91db`. The search code changed after the held-out set was frozen, so its score is now a
regression check, not a held-out result.

## Gold rules

* `gold.any`: a hit when at least one listed source id is retrieved (`career_node:<slug>`, `institute:<id>`, `book:<id>`).
  Rank is measured among sources of the same type, because the context lists institutes before career nodes by design.
* `gold.within`: institute ids allowed to be cited; any other institute is a violation. An empty list means "cite no institute".
* `expect`: rules for answer-level checks (no money figure, should refuse, guardrail labels).
* Gold comes from SQL over the database or hand-written intent, never from retriever output. `hand_curated` questions
  are written by intent ("pilot banne ke liye kya padhe") and resolved to exact database names; the build fails if a name is missing.

On 2026-12-25 one college's phone number was removed from its name in the 2026-11-03 context files and in
`heldout/gemini/answers.jsonl` and `ratings.csv`. Nothing else in them changed; `run_meta.json` keeps the hashes from the
run as `*_sha256_as_run`.

## What still needs a person or a key

1. **Grounded vs ungrounded Gemini** (needs `GEMINI_API_KEY`; sends question text and CareerPath records to Google):
   ```bash
   export GEMINI_API_KEY=...            # your own key; never commit it
   python3 tooling/eval_gemini_ablation.py run --dry-run      # offline check first
   python3 tooling/eval_gemini_ablation.py run --limit 20     # small paid trial
   python3 tooling/eval_gemini_ablation.py run                # all non-guardrail questions, both arms
   python3 tooling/eval_gemini_ablation.py sheet              # blind ratings.csv + key.json
   # a person fills the r_* columns in research/eval/gemini/ratings.csv (see RATING_GUIDE.md), then:
   python3 tooling/eval_gemini_ablation.py score
   ```
   The grounded arm copies `GuidedAiPrompts.answer`; update `GROUNDED_PROMPT` if that prompt changes. Record the model id and date.
2. **Human verification** (rules per column: `verification/CHECKING_GUIDE.md`): open each `evidence_url`, fill `v_*` columns with `correct`, `incorrect` or `cannot_check`, then
   `python3 tooling/verification_sample.py score` for precision with 95% intervals. Use a different person from whoever built the rows.
3. **Semantic retrieval arm:** needs the embedding index built on a device or with the API; extend the Dart harness with the
   same injected `SemanticIndexService` the app uses.
4. **Devices and students:** see `docs/research/STUDY_PROTOCOL.md`.
