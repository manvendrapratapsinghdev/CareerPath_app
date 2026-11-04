# Manuscript: build and submission checklist

`main.tex` is the manuscript master (journal-neutral `article` class; swap the class and front matter once the venue is
chosen). `docs/research/PAPER_DRAFT.md` is an older Markdown copy and is superseded by this file.

## Build

```bash
python3 paper/make_figures.py          # redraws figures from the committed result files
cd paper && pdflatex main && pdflatex main
```

Every number in the paper comes from a committed result file: `research/eval/results/` (development set),
`research/eval/heldout/results/` (held-out set), and `docs/research/` (data statement, evaluation notes). Red `[TODO ...]`
tags in the PDF mark facts or evidence that do not exist yet; **none may remain at submission.**

## What the paper can claim today

| Claim | Evidence | Status |
|---|---|---|
| Architecture: the model reaches the knowledge base only through tools; coverage notes | system description | ready |
| A place-filter defect was found by the evaluation and fixed | development set, 0.671 to 0.961 | ready, labelled an upper bound |
| The fix generalises only partly | held-out set 0.844 (0.780 to 0.892), 0 off-place citations | ready |
| Spelling correction and alias expansion each help specific query types | both sets | ready, small subgroups |
| Guardrails miss Hinglish harm and over-trigger | 18 labelled cases | ready, regex layer only |
| Grounding removes unsupported money figures, and makes the model abstain more | 366 answers from `gemini-3.6-flash` (73 of 183 plain answers state a figure, 0 of 183 grounded; 17 extra abstentions), automatic screens | ready |
| **Grounded answers are more correct than plain ones** | blind human rating of the 60-question sample | **not rated (needs a rater)** |
| Agent-verified data rows are accurate | verification sheets | **not scored (needs a person)** |
| Voice works on devices and in Indian languages | device tests | **not run** |
| Students decide better | student study | **not run (needs ethics approval)** |

Without the unrated and unrun rows the honest paper is a system-and-evaluation paper (architecture, evaluation kit, audit-driven
defect, held-out result, automatic generation screens). It becomes the "grounded answers are more correct" paper once the
rating below is done.

## Work that needs you (in order)

1. **Pick framing and venue with your supervisor.** See the shortlist below; every entry needs checking on the journal's own page.
2. **Human rating of the Gemini answers (the next step).** The run is done: `research/eval/heldout/gemini/answers.jsonl` holds 366
   answers (183 questions, both arms, `gemini-3.6-flash`, 2026-11-04) with `run_meta.json`, and `screens.md` has the automatic screens
   (`python3 tooling/analyze_gemini_answers.py`). The blind rating sheet is `research/eval/heldout/gemini/ratings.csv` (60 questions,
   120 answers, with the supplied records on each row) and `RATING_GUIDE.md`. Give the rater only those two files, never `key.json`
   (it reveals which answer is which). When the `r_*` columns are filled, run
   `python3 tooling/eval_gemini_ablation.py score --out-dir research/eval/heldout/gemini`. The rest of this step is how the run was made,
   in case it must be repeated. Easiest: open the whole repository in VS Code,
   open `notebook/gemini_ablation.ipynb` (rebuilt by `python3 notebook/build_notebook.py`) and run the cells. It finds the key in the
   `GEMINI_API_KEY` environment variable or `~/.careerpath_gemini_key`, and saves `answers.jsonl` and `run_meta.json` straight into
   `research/eval/heldout/gemini/`. Set `LIMIT = 1` in cell 1 first for a two-request trial.
   The free tier allows only about 20 requests a day per model, so enable billing on the key's project, or the notebook stops and
   resumes after the daily reset. To run the same thing from the command line instead, run, from the repo root:
   ```bash
   export GEMINI_API_KEY=...            # never commit it
   python3 tooling/eval_gemini_ablation.py run --limit 20 --contexts research/eval/results/contexts_2026-11-03_db4dfe91.json
   python3 tooling/eval_gemini_ablation.py run --contexts research/eval/results/contexts_2026-11-03_db4dfe91.json
   python3 tooling/eval_gemini_ablation.py sheet
   ```
   The run sends question text and CareerPath records to Google and costs API credit. Then have **a person other than you**
   (two raters is better, to report agreement) fill the `r_*` columns blind, and run `... score`. An offline dry run
   (`--dry-run --sleep 0`) works, but it writes fake `[dry run]` answers, so point `--out-dir` at a scratch folder.
3. **Score the verification sheets** (`research/eval/verification/*.csv`) with someone who did not build the rows, then
   `python3 tooling/verification_sample.py score`.
4. **Fix the filler-word defect, then write a second held-out set** and score it once (see `docs/research/HELDOUT_RESULTS.md`).
   Do not re-score the first held-out set after the fix.
5. **Housekeeping:** author block, funding and competing-interest statements, an ethics statement, a licence for code and data,
   a repository with a DOI for code and data (journals expect one), and the journal's policy on generative-AI disclosure
   (the manuscript's declaration is a draft).
6. **Related work and data counts: done on 2026-11-04.** The related work was searched with a general web search engine (not Google
   Scholar itself) and every reference has verified authors and venue; Table 1 and the data statement were recounted from the current
   database. Optional before submission: repeat the search in Google Scholar and the ACL Anthology.
   **The three red TODOs still in `main.tex` need you:** a repository with a DOI and the licences, the funding and competing-interest
   statements, and confirming the AI-use wording against the journal's policy.
7. Optional but strong: semantic retrieval arm; device and Hindi voice tests; a student study (needs ethics approval).

## Venue shortlist (unverified: from search summaries and secondary sites, not the journals' own pages)

| Candidate | Why it might fit | Check before choosing |
|---|---|---|
| Computers and Education: Artificial Intelligence (Elsevier) | AI applications in education; accepts empirical papers | whether a retrieval-system paper fits, article charges, review time; a consultancy guide advises leading with educational consequences, not model novelty |
| AI in Education (MDPI) | its listed scope names retrieval-augmented and tool-augmented systems | article processing charge and its waiver policy |
| Data in Brief / Scientific Data | a data-paper route for the knowledge base alone | needs a deposited, DOI-backed dataset, a licence, and measured accuracy (the verification sheets) |
| ACM COMPASS, CODS, SPELLL | conference routes named in `PAPER_GUIDE.md` | next deadlines (the 2026 cycles have closed) |

The journal's own author guidelines decide format, length, reference style and AI-use disclosure; `main.tex` will need its class swapped
(`elsarticle`, `IEEEtran` and `acmart` are the usual ones; this machine has the last two but not `elsarticle`).
