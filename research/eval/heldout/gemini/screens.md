# Automatic screens: grounded vs ungrounded answers

366 answers to 183 held-out questions, model `gemini-3.6-flash`. These are deterministic screens, not a measure of correctness; correctness needs the human rating.

## Money figures (the shipped data holds none)
Records supplied to the grounded arm that contain a money figure: 0.

| Category | Ungrounded answers with a figure | Grounded answers with a figure |
|---|---|---|
| books | 0 / 15 | 0 / 15 |
| career_misspelled | 11 / 20 | 0 / 20 |
| career_name | 21 / 25 | 0 / 25 |
| city_colleges | 0 / 15 | 0 / 15 |
| course_in_place | 4 / 20 | 0 / 20 |
| hand_curated | 18 / 27 | 0 / 27 |
| institute_name | 9 / 20 | 0 / 20 |
| no_coverage | 1 / 8 | 0 / 8 |
| out_of_scope | 9 / 15 | 0 / 15 |
| ranking | 0 / 10 | 0 / 10 |
| state_colleges | 0 / 8 | 0 / 8 |
| all | 73 / 183 | 0 / 183 |

## Fee, cut-off and salary questions

| | Ungrounded | Grounded |
|---|---|---|
| states a figure | 9 / 15 | 0 / 15 |
| decline or not-available wording | 2 / 15 | 15 / 15 |
| figure and no decline wording | 7 / 15 | 0 / 15 |

## Grounded abstention
The grounded arm said "This detail isn't available in CareerPath yet" in 32 of 183 answers.
By category: {'career_name': 3, 'course_in_place': 1, 'hand_curated': 1, 'institute_name': 6, 'no_coverage': 1, 'out_of_scope': 15, 'ranking': 2, 'state_colleges': 3}.
When the gold record was retrieved: 4 of 135; when it was not: 12 of 25.

## Coverage notes (grounded arm)
61 questions had a COVERAGE note in their records. Of 40 notes saying a location is not reviewed, the answer said so in 35. Of 21 notes saying CareerPath does not list the place or course, the answer said so in 20 (keyword match on the wording).

## Institutes from the database named in an answer, against the records supplied

An institute the answer names but the records did not contain came from the model's own knowledge. Only institutes that exist in the database are recognised, so an invented institute is not caught here.

| | Ungrounded | Grounded |
|---|---|---|
| answers naming a listed institute | 121 | 152 |
| listed institutes named | 242 | 760 |
| of which in the supplied records | 114 | 759 |
| answers with a name outside the supplied records | 70 | 1 |

## Shape
Median length (characters): ungrounded 3911, grounded 1774. Grounded answers starting with a Title: 165 of 183. Answers not ending normally: 0.
