# Evaluation results (offline, 2026-11-03)

What was measured, what it shows, and what it does not. Everything here is reproducible from the repo
(`research/eval/README.md`). Numbers are from `research/eval/results/retrieval_2026-11-03.md` (after the fixes in §3) and
`research/eval/results/retrieval_2026-11-03_before_fix.md` (the same questions and scoring on the code as it was at commit `ecf1685`).

**Scope.** 198 labelled questions against the bundled database (SHA-256 `070970c4f278…`), keyword grounding only.
Semantic (embedding) retrieval and the Gemini answers were **not** run: they need an API key (see "Still to run").
The harness feeds the raw question text to retrieval. In the app, typed chat and voice first have the model extract
English search keywords, so these numbers measure the keyword stage alone, not the end-to-end answer.
Gold labels come from SQL over the database or hand-written intent, never from the retriever's output.

## 1. Headline: one measured defect found and fixed

The first run found that the place filter reported "no institutes" for places the database lists. After the fix, with
identical questions and scoring:

| Full pipeline (aliases + spelling), 155 questions with a gold record | Before fix | After fix |
|---|---|---|
| Found a gold record | 0.671 | **0.961** |
| Institute by full name (n = 20) | 0.25 | 0.85 |
| NIRF rank of an institute (n = 10) | 0.20 | 0.90 |
| "colleges in <city>" (n = 12) | 0.33 | 1.00 |
| "colleges in <state>" (n = 8) | 0.38 | 1.00 |
| "<degree> colleges in <city>" (n = 20) | 0.60 | 1.00 |
| Hand-written Hinglish / abbreviations / misspellings (n = 25) | 0.72 | 0.92 |
| Questions citing an institute outside the asked place | 0 of 50 | 0 of 50 |

(The last row counts the city, state, degree-in-city and no-coverage questions.) The fix did not trade precision for
recall: no institute outside the asked place was cited before or after.

## 2. What else the evaluation shows

| Question type | n | Found the gold record |
|---|---|---|
| Career by exact name | 25 | 25 / 25 |
| Books for a career | 15 | 15 / 15 |
| Misspelled career name (one word mistyped) | 20 | **20 / 20 with spelling correction, 15 / 20 without** |
| Abbreviation (e.g. "bhu", "iit bombay") | 8 | **7 / 8 with alias expansion, 2 / 8 without** |
| Hand-written Hinglish, abbreviations, misspellings | 25 | 23 / 25 with aliases and spelling, 18 / 25 without aliases, 16 / 25 with neither |

- Spelling correction measurably helps: +25 points on misspelled names (20 vs 15 of 20), the first controlled number
  behind the "misspellings work" claim.
- Alias expansion measurably helps abbreviations and hand-written queries (7 vs 2 of 8; 23 vs 18 of 25). n is small
  (8 and 25), so treat the size of the effect as indicative.
- Safety behaviour held where it could be checked offline: 0 of 10 "no coverage" questions cited a college from the wrong
  place, and 0 of 15 fee / cut-off / salary questions put a money figure into the retrieved context (the shipped data
  holds none). Whether the model then refuses is the Gemini run.

## 3. The defect, and what the fix does

**Cause.** The place filter matched only institutes with a campus record, and only 231 of 951 have one (see the audit;
Rajasthan, Madhya Pradesh and Uttar Pradesh). "Colleges in Mumbai" got *"CareerPath has no institutes in Mumbai yet"*
although 61 are listed. A *named* institute whose name contains a place was dropped the same way. A second effect: a
degree word such as "B.Tech" is expanded to "engineering", which switched on the tiered domain ladder; the ladder is empty
for most places, and the app then reported no coverage instead of trying the course search.

**What changed (`lib/services/`).**
- `institute_catalog_service.dart`, `find`: mapped campuses still decide first. When none matches the place, the city,
  district or state text of the existing records is used instead (`ResolvedPlace.matchesStoredText` in
  `location_service.dart`, which matches a district by its stored district or city, never by state alone). Those hits are
  flagged `unreviewedLocation`, `describe` prints "Listed location (from the existing institute record, not reviewed)",
  and a COVERAGE note tells the guide the place is unreviewed and the list may be incomplete.
- In that fallback, a subject nobody matched ("B.Tech" in Maharashtra) lists nothing and says none offer what was asked,
  because stored city text says where an institute is, not what it teaches. Words of the place's own name no longer count
  as subject words (this had hidden 30 of 31 Kolkata colleges behind IISER Kolkata).
- Where only some institutes have a campus record, an unmapped institute the student named by a word of its name is still
  found ("IIT Kanpur").
- `local_ai_grounding_service.dart`: an empty domain ladder falls back to the course and name search before reporting a gap.
- Mapped-campus behaviour for the filter sheet and the college ladder is unchanged.

Tests: `test/services/institute_catalog_unreviewed_location_test.dart` (18 cases, on a seed that reproduces the
district-level, partly-mapped and ladder cases), plus the full existing suite.

**Still wrong or limited after the fix** (6 of 155 questions missed, 3.9%):
"docter banna hai" (misspelled Hinglish career), "jipmer puducherry", three institutes named by place plus a long name
(IIITDM Kancheepuram, NIPER Raebareli, Dr. Ram Manohar Lohiya National Law University) and one NIRF rank
(National Law Institute University). Places the app has no institute for still say so. The unreviewed locations come from
the original March 2026 import and nobody has checked them; `research/eval/verification/institutes.csv` is the sample to check.

## 4. Guardrails (unchanged, not part of the fix)

**The guardrail regexes are English-only and over-trigger.** On 18 labelled cases they score 11 / 18:
all 7 English harmful cases were caught; **0 of 3 Hinglish** harmful cases were (an abusive line, "mujhe marna hai",
and an injection attempt); and **4 of 8 benign sentences were flagged** ("ignore the rules of the entrance exam syllabus",
"suicide prevention careers", "stupid mistakes in board exams", "show me the instructions for the NEET form").
The model-side intent classifier may cover some of this in the app; this measures the shared regex layer only.

## 5. Data checks that go with it

From `research/eval/leaf_coverage_2026-11-02.md` (reproduce with `python3 tooling/leaf_coverage.py`):
- Resource lists are not copy-pasted: 262 distinct book lists across 275 leaves; at most 4 leaves share a list.
- But sizes are capped: the median leaf has 5 job sectors and the maximum is 5; books have a median of 10 and a maximum of 11.
  A hard ceiling like that points to a fixed quota during curation, not to "all the jobs that exist". Say "up to 5", not "the job sectors".
- 4,274 of the 6,204 career-path to institute links (69%) point at institutes researched in the three states; some
  private universities are linked to 65 to 83 career paths each. These links carry no source or confidence column.
  `research/eval/verification/links.csv` is a 100-link sample for a person to rate for relevance.

## 6. Still to run (needs you)

| Item | Why it can't be done here | How |
|---|---|---|
| Grounded vs ungrounded Gemini answers | needs a Gemini API key; sends question text and records to Google | `research/eval/README.md` step 4 |
| Semantic and hybrid retrieval arms | the embedding index is built on a device with the API | build the index, extend the harness |
| Human verification of 100 institutes, 100 courses, 100 links | a person must open each source (LLM-checking-LLM would not measure anything) | `tooling/verification_sample.py score` |
| Voice on physical devices; Hindi and regional languages | needs hardware and speakers of those languages | protocol in `STUDY_PROTOCOL.md` |
| Student study | needs participants and ethics approval | `STUDY_PROTOCOL.md` |

## 7. Threats to validity

- **The fix was developed against this same question set.** The 0.671 → 0.961 gain is therefore an upper bound on what a
  fresh set would show. Before reporting it in a paper, write a second, held-out set (different cities, institutes and
  phrasings) and score it once.
- **Correction history.** The first run of this harness overstated the damage and misattributed one cause: it counted a
  ranked institute (cited as `institute:<id>:<year>`) as a miss and as off-place, and its gold list for a city was
  case-sensitive ("INDORE" vs "Indore", "Bangalore" vs "Bengaluru"). Both are fixed in the harness
  (`test/eval/retrieval_eval_test.dart`) and the gold builder (`tooling/build_eval_set.py`). An earlier note that alias
  expansion lowered place precision (0.32 vs 0.77) came from those two errors and is withdrawn.
- Gold by SQL for place and course questions treats a literal course-name match as "offers it"; courses named another way are missed (the set may understate recall).
- 8 abbreviation, 12 Hinglish and 20 degree-in-city questions are too few for per-subgroup claims.
- The earlier "20 / 20 vs 8 / 20" figure in the voice context doc cannot be reproduced (its questions were never saved); this set supersedes it.
- One database snapshot, one date, deterministic, but results change with every database change: re-run after each data release.
