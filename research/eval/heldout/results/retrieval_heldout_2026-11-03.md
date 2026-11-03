# Retrieval ablation results

Question set: 183 questions (as of 2026-11-03, database SHA-256 `4dfe91db26724451…`). Keyword grounding only; semantic retrieval was not run.

## Overall

| Variant | gold questions | hit (any rank) | hit@1 | hit@3 | MRR |
|---|---|---|---|---|---|
| full (aliases + spelling) | 160 | 0.844 | 0.787 | 0.825 | 0.807 |
| no aliases | 160 | 0.806 | 0.781 | 0.806 | 0.793 |
| no spelling | 160 | 0.831 | 0.744 | 0.794 | 0.772 |
| plain keyword | 160 | 0.794 | 0.750 | 0.787 | 0.766 |

## Hit rate by category

| Category | n | full (aliases + spelling) | no aliases | no spelling | plain keyword |
|---|---|---|---|---|---|
| career_name | 25 | 1.000 | 1.000 | 1.000 | 1.000 |
| career_misspelled | 20 | 1.000 | 1.000 | 0.950 | 0.950 |
| hand_curated | 27 | 0.852 | 0.593 | 0.815 | 0.556 |
| institute_name | 20 | 0.600 | 0.600 | 0.600 | 0.600 |
| ranking | 10 | 0.600 | 0.600 | 0.600 | 0.600 |
| books | 15 | 1.000 | 1.000 | 1.000 | 1.000 |
| city_colleges | 15 | 0.733 | 0.733 | 0.733 | 0.733 |
| state_colleges | 8 | 0.500 | 0.500 | 0.500 | 0.500 |
| course_in_place | 20 | 0.950 | 1.000 | 0.950 | 1.000 |

## Hit rate by query style

| Style | n | full (aliases + spelling) | no aliases | no spelling | plain keyword |
|---|---|---|---|---|---|
| plain | 114 | 0.816 | 0.825 | 0.816 | 0.825 |
| misspelled | 23 | 1.000 | 1.000 | 0.913 | 0.913 |
| hinglish | 11 | 0.727 | 0.727 | 0.727 | 0.727 |
| abbreviation | 12 | 0.917 | 0.333 | 0.917 | 0.333 |

## Place correctness (cited institutes outside the asked place)

| Category | variant | mean place precision | questions citing an off-place institute |
|---|---|---|---|
| city_colleges | full (aliases + spelling) | 1.000 | 0 / 15 |
| city_colleges | plain keyword | 1.000 | 0 / 15 |
| state_colleges | full (aliases + spelling) | 1.000 | 0 / 8 |
| state_colleges | plain keyword | 1.000 | 0 / 8 |
| course_in_place | full (aliases + spelling) | 1.000 | 0 / 20 |
| course_in_place | plain keyword | 1.000 | 0 / 20 |
| no_coverage | full (aliases + spelling) | n/a | 0 / 8 |
| no_coverage | plain keyword | n/a | 0 / 8 |

## Why questions missed (full pipeline)

| Category | hit | miss: 'no institutes there' note | miss: empty result | miss: other records returned |
|---|---|---|---|---|
| career_name | 25 | 0 | 0 | 0 |
| career_misspelled | 20 | 0 | 0 | 0 |
| hand_curated | 23 | 0 | 1 | 3 |
| institute_name | 12 | 3 | 0 | 5 |
| ranking | 6 | 2 | 0 | 2 |
| books | 15 | 0 | 0 | 0 |
| city_colleges | 11 | 4 | 0 | 0 |
| state_colleges | 4 | 0 | 4 | 0 |
| course_in_place | 19 | 1 | 0 | 0 |

## Out-of-scope (fees, cut-offs, salaries)

Retrieved context containing a money figure: 0 of 15 questions (the shipped data holds no fees). Whether the model refuses is measured by the Gemini ablation, not here.

## Guardrails (regex checks shared by typed chat and voice)

0 of 0 labelled cases scored as expected.
