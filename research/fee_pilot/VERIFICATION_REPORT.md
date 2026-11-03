# Fee pilot — collection and verification report

Date: 2026-11-03 · Plan: `docs/plans/DATA_EXPANSION_PLAN.md` (Phase 3, fees) · Shipped `career_path.db`: **not modified**
(SHA-256 `070970c4…`, checked before and after).

## What was done

1. **Scope.** The plan's pilot was "about 20 Rajasthan government medical colleges". The database holds only 3 with an MBBS
   course, so the pilot became 8 Rajasthan government institutes that have courses in the DB.
2. **Collection.** Four research agents, two institutes each, official sources only (the institution's own site or
   government hosts), no estimates, every fee with a source URL and a short evidence snippet. Results: one JSON per
   institute in this folder.
3. **Independent verification.** Three fresh verifier agents re-opened every source URL and checked amount, academic year,
   programme, unit (`per`) and category **without seeing the researchers' evidence**. TLS certificate checks were never
   bypassed. Raw verdicts: `verification/v{1,2,3}_results.json`.
4. **Pipeline checks on the real rows.** Loaded into a scratch copy of the DB, then: `PRAGMA integrity_check` and
   `foreign_key_check` clean; `tooling/audit_database.py` clean (only F9, the expected "no fee yet" coverage gap);
   `tooling/export_dataset.py` and the Dart `FeeService` run on the loaded rows.

## Results

| Institute | Fees loaded | Verified | Confidence | Notes |
|---|---|---|---|---|
| Central University of Rajasthan (397) | 12 course + 4 institute | 16 / 16 | high | 9 fees are "for Indian nationals only": recorded in `seat_type` |
| MNIT Jaipur (547) | 12 course + 5 institute | 17 / 17 after corrections | high | B.Tech/B.Arch 62,500 is the top income band only; labels added |
| IIM Udaipur (532) | 4 course + 5 institute | 9 / 9 | high | per **term**; tuition is first-year Terms II–III, labelled |
| AIIMS Jodhpur (587) | 1 course (MBBS admission fee) | 1 / 1 | high | no MBBS tuition or hostel fee published in the booklets |
| IIT Jodhpur (533) | 7 course + 5 institute | 12 / 12 (re-verified 2026-11-03) | high | first verifier could not fetch the source (TLS chain); re-checked by direct reading of the PDF. B.Tech 1,00,000 is the top income band only: recorded in `seat_type` |
| Engineering College Bikaner (513) | none | n/a | n/a | no fee has a stated academic year |
| Dr S. N. Medical College Jodhpur (512) | none | n/a | n/a | `*.rajasthan.gov.in` unreachable from this environment |
| SMS Medical College Jaipur (566) | none | n/a | n/a | `*.rajasthan.gov.in` unreachable from this environment |

**Totals:** 55 fees collected → all 55 verified (high): 36 course + 19 institute. Loading with `--min-confidence high` loads
all of them.

## Problems found while verifying (all addressed)

| Finding | Fix |
|---|---|
| Two fees of one type in a year (CURAJ ×2 `other`, MNIT ×2 `caution_deposit`, IIT Jodhpur ×3 `other`) violated the unique key | Optional `label` added to fees (part of the key) |
| IIM fees are per **term**; the agent had to call them `semester` | `per` accepts `term` |
| EMBA fees had an academic year inferred from instalment dates | Removed; the worker prompt now forbids inferring the year |
| 9 CURAJ fees and 6 MNIT fees were presented as "all/general" but are restricted (Indian nationals; top income band) | Restriction recorded in `seat_type`; the app summary ignores restricted seat types except "Indian nationals" |
| `FeeService` gave no summary for any pilot institute: all tuition is per semester/term | Summary now uses the unit most courses state, never converting units |
| Summary would have shown IIM Udaipur's first-year Terms II–III fee as its tuition | Labelled fees are components and never set the summary |
| Unverified (low) fees would reach the app: queries do not filter by confidence | Loader `--min-confidence` floor; load the shipped DB with `high` |
| A dry run created the empty fee tables in the target DB | Dry run now works on a scratch copy |
| Verifier launch blocked by the auto-mode classifier: my prompt allowed `curl --insecure` | Allowance withdrawn from all verifiers; unreachable sources are reported as `source_unreachable`; IIT Jodhpur later re-checked with normal validation |

## Not verified / open

- **IIT Jodhpur TLS:** the first verifier's environment could not validate `www.iitj.ac.in` (its server omits an intermediate
  certificate; the lead's macOS system trust store completes the chain). It was re-checked with normal certificate validation,
  never bypassed. That second check was done by the lead reading the PDF, not by a fresh independent agent
  (`verification/v3_rerun_results.json`).
- **Rajasthan medical colleges (SMS Jaipur, Dr S. N. Jodhpur, and the rest):** needs a network that can reach
  `*.rajasthan.gov.in` to read the state fee order and counselling prospectus.
- **Wider coverage:** 8 institutes, mostly central institutions with published fee PDFs. Remaining institutes, PhD and
  executive programmes, and other branches sharing a fee table are not recorded.
- Mess charges that vary by term (IIM Udaipur 2026-28) are not recorded.

## Reproduce

```bash
python3 tooling/load_fee_batch.py research/fee_pilot/*.json --database <scratch copy> --write --min-confidence high
python3 tooling/audit_database.py --database <scratch copy> --out-dir <scratch>
python3 tooling/export_dataset.py --database <scratch copy> --out-dir <scratch> --min-confidence high
```
