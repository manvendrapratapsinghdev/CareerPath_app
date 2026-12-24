# Manual checking guide

Three sheets, 100 rows each. For every row, open the official website yourself, compare, and type one word in each
`v_` column. **Do the checking by hand: no ChatGPT, Gemini or any other AI tool, and no copying verdicts between rows.**

## The three words

| Type exactly | When |
|---|---|
| `correct` | The official website (or the government list) shows the same thing as the row. Small spelling or capitalisation differences are fine. |
| `incorrect` | The website shows something different, or clearly shows it is not there. |
| `cannot_check` | You cannot decide: the site is down after a second try, or it does not state this detail. |

Any other word (or a typo) makes the scorer stop and name the row, so you can fix it.
Put your name or initials in `reviewer`. Use `notes` for what was wrong, e.g. "site says 4 years", "domain is for sale".

## institutes.csv: three checks per row

Open `website` (or `evidence_url`).

- **`v_identity`**: an institute with this `name` exists in this `city` and `state`.
- **`v_website`**: `website` is the institute's own official site. `incorrect` if it belongs to another institution,
  is parked or for sale, or is a listing portal (Shiksha, Collegedunia, CollegeDekho and similar).
- **`v_type_group`**: `institution_type` matches what the site or the UGC/AICTE list says (government college, state
  university, private university, deemed university, ...). If `group_code` or `family_slug` is filled, judge them too.

## courses.csv: two checks per row

Open `evidence_url`. If it fails, find the course from the institute's home page.

- **`v_exists`**: this institute offers this `course` (and `specialization`, if given).
- **`v_level_duration`**: `level` (Undergraduate, Postgraduate, Diploma, Certificate, Doctorate) and `duration` match
  the site. If the row says "Not stated" and the site states nothing either, that is `correct`. If the row gives a
  duration the site does not mention, use `cannot_check`.

## links.csv: one check per row

- **`v_relevant`**: the `institute` offers at least one programme that leads to the `career_path`
  (for example a B.Des for "Fashion Designer"). Check the institute's programme list.
  `cannot_check` if the site does not list its programmes.

## Saving

- **Excel:** File → Save As → **CSV UTF-8 (Comma delimited)**. Plain "CSV" can damage non-English characters.
- **Numbers:** File → Export To → CSV, text encoding **Unicode (UTF-8)**.
- Keep the same file names and the same columns; do not sort or delete rows.

You can do the sheets in any order and over several sittings. A fair pace is 1–2 minutes a row,
so roughly 5–8 hours in all.

## Scoring (after you finish)

```bash
python3 tooling/verification_sample.py score
```

It prints, for each check, the share of decided rows that are `correct`, with a 95% confidence interval, split by
sample stratum, and counts the `cannot_check` and blank rows separately.
