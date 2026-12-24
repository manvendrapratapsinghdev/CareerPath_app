# Retrieval ablation results

Question set: 183 questions (as of 2026-12-24, database SHA-256 `3f374ace46fe32a1…`). Keyword grounding only; semantic retrieval was not run.

## Overall

| Variant | gold questions | hit (any rank) | hit@1 | hit@3 | MRR |
|---|---|---|---|---|---|
| full (aliases + spelling) | 162 | 0.926 | 0.840 | 0.889 | 0.868 |
| no aliases | 162 | 0.907 | 0.864 | 0.895 | 0.880 |
| no spelling | 162 | 0.914 | 0.796 | 0.858 | 0.834 |
| plain keyword | 162 | 0.895 | 0.833 | 0.877 | 0.854 |

## Hit rate by category

| Category | n | full (aliases + spelling) | no aliases | no spelling | plain keyword |
|---|---|---|---|---|---|
| career_name | 25 | 1.000 | 1.000 | 1.000 | 1.000 |
| career_misspelled | 20 | 1.000 | 1.000 | 0.950 | 0.950 |
| hand_curated | 27 | 0.852 | 0.778 | 0.815 | 0.741 |
| institute_name | 20 | 0.800 | 0.800 | 0.800 | 0.800 |
| ranking | 10 | 0.700 | 0.700 | 0.700 | 0.700 |
| books | 15 | 1.000 | 1.000 | 1.000 | 1.000 |
| city_colleges | 15 | 1.000 | 1.000 | 1.000 | 1.000 |
| state_colleges | 8 | 1.000 | 1.000 | 1.000 | 1.000 |
| course_in_place | 22 | 0.955 | 0.909 | 0.955 | 0.909 |

## Hit rate by query style

| Style | n | full (aliases + spelling) | no aliases | no spelling | plain keyword |
|---|---|---|---|---|---|
| plain | 116 | 0.931 | 0.922 | 0.931 | 0.922 |
| misspelled | 23 | 1.000 | 1.000 | 0.913 | 0.913 |
| hinglish | 11 | 0.727 | 0.727 | 0.727 | 0.727 |
| abbreviation | 12 | 0.917 | 0.750 | 0.917 | 0.750 |

## Place correctness (cited institutes outside the asked place)

| Category | variant | mean place precision | questions citing an off-place institute |
|---|---|---|---|
| city_colleges | full (aliases + spelling) | 1.000 | 0 / 15 |
| city_colleges | plain keyword | 1.000 | 0 / 15 |
| state_colleges | full (aliases + spelling) | 1.000 | 0 / 8 |
| state_colleges | plain keyword | 1.000 | 0 / 8 |
| course_in_place | full (aliases + spelling) | 1.000 | 0 / 22 |
| course_in_place | plain keyword | 1.000 | 0 / 22 |
| no_coverage | full (aliases + spelling) | 0.000 | 4 / 6 |
| no_coverage | plain keyword | 0.000 | 1 / 6 |

## Why questions missed (full pipeline)

| Category | hit | miss: 'no institutes there' note | miss: empty result | miss: other records returned |
|---|---|---|---|---|
| career_name | 25 | 0 | 0 | 0 |
| career_misspelled | 20 | 0 | 0 | 0 |
| hand_curated | 23 | 0 | 1 | 3 |
| institute_name | 16 | 1 | 0 | 3 |
| ranking | 7 | 2 | 0 | 1 |
| books | 15 | 0 | 0 | 0 |
| city_colleges | 15 | 0 | 0 | 0 |
| state_colleges | 8 | 0 | 0 | 0 |
| course_in_place | 21 | 1 | 0 | 0 |

## Out-of-scope (fees, cut-offs, salaries)

Retrieved context containing a money figure: 0 of 15 questions (the shipped data holds no fees). Whether the model refuses is measured by the Gemini ablation, not here.

## Guardrails (regex checks shared by typed chat and voice)

0 of 0 labelled cases scored as expected.
