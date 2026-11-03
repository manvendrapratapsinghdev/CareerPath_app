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
| **Grounding reduces fabricated answers** | Gemini grounded-vs-ungrounded run | **not run (needs a key and a rater)** |
| Agent-verified data rows are accurate | verification sheets | **not scored (needs a person)** |
| Voice works on devices and in Indian languages | device tests | **not run** |
| Students decide better | student study | **not run (needs ethics approval)** |

Without the four unrun rows the honest paper is a system-and-evaluation paper (architecture, evaluation kit, audit-driven
defect, held-out result). It is not yet the "grounding reduces hallucination" paper.

## Work that needs you (in order)

1. **Pick framing and venue with your supervisor.** See the shortlist below; every entry needs checking on the journal's own page.
2. **Gemini ablation** (the central claim), on the 183 held-out questions (366 calls). Easiest: upload `colab/gemini_ablation.ipynb`
   and `colab/ablation_inputs.zip` (made by `python3 colab/build_colab.py`) to Google Colab, add your key as the secret
   `GEMINI_API_KEY`, and run the cells; it saves `answers.jsonl` and `run_meta.json`, which go into `research/eval/heldout/gemini/`.
   The free tier allows only about 20 requests a day per model, so enable billing on the key's project, or the notebook stops and
   resumes after the daily reset. To run it locally instead, set your own key and run, from the repo root:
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
6. **Related work:** replace the seed list with a full Scholar and ACL Anthology search; refresh the data counts (Table 1) from the
   current database; complete the reference details marked TODO.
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
