# CareerPath — How to turn this project into a paper

Sources used: the M.Tech report (PDF, 14 pp, 15 Apr 2026), `PROJECT_PROPOSAL.md`, `docs/context/VOICE_AGENT_CONTEXT.md`,
`docs/AI_CHAT_DIRECT_GEMINI_ARCHITECTURE.md`, `research/audit/db_audit_2026-11-02.md`, the bundled `career_path.db`, and git history
(207 commits, 2026-03-02 → 2026-11-02). Counts below were re-queried from the DB on 2026-11-02 unless marked *(doc)*.

---

## 1. The honest starting point

The M.Tech report describes a **system** (Flutter app + React admin + Python API + SQLite). A system description alone is a
project report, not a paper. A paper needs **one claim** and **evidence for it**. The app has since grown into something with
several defensible claims; pick one and let the rest be supporting detail.

The current report is also out of date against the code:

| Report says | Code today |
|---|---|
| App reads a backend API | App is offline-first, reads a bundled read-only SQLite DB; API client is legacy |
| Future work: search, recommendations, AI | Hybrid keyword + semantic retrieval, Gemini typed chat and realtime voice agent already built |
| Resources: books, institutes, job sectors | Plus 8,376 courses, NIRF rankings, institution taxonomy (groups, families, tiers), locations (states, districts, places) |

## 2. Pick one contribution (recommended order)

| # | Framing | Core claim | Strength | Gap before you can submit |
|---|---|---|---|---|
| A | **Grounded voice/chat guidance for low-resource students** | A structured, on-device knowledge base + tool-grounded LLM answers career/college questions without inventing fees, cut-offs or salaries, in Indian languages (11 UI locales, 10 voice input languages) | Most novel; real engineering (echo-aware barge-in, hybrid retrieval, guardrails) | Needs an evaluation set and a baseline (plain Gemini without grounding) |
| B | **Closing the "discovery gap" with a structured career tree** | Showing the full stream→leaf tree surfaces options students would not have queried | Matches your problem statement; HCI/ICTD fit | Needs a user study (even n≈20–30) |
| C | **Building a verified Indian institution dataset** | A reproducible pipeline (official lists, NIRF, agent-assisted research, audit) yields a classified institution taxonomy | Strong data/resource-paper angle; audit tooling already exists | Needs inter-annotator or source-verification accuracy numbers; coverage is uneven (see §5) |

**Recommendation:** A as the main paper, with C as its dataset section. B is a separate follow-up study (and is the only one
that needs real students). Do not try to publish all three in one paper.

## 3. Evidence you already have

**System scale**
- 132 Dart files in `lib/` (about 90 excluding generated l10n *(doc)*), 67 test files, 401 passing tests and clean `flutter analyze` *(doc, 2026-10-02)*.
- Content: 3 streams, 380 career nodes (275 leaves, 17 roots) *(doc)*, 1,111 books, 951 institutes, 8,376 courses, 476 job sectors, 576 NIRF 2025 ranking rows.
- Taxonomy: 708 institutes classified into groups (G1 148, G2 59, G3 200, G4 140, G5 14, G6 101, G9 13, G10a 8, G10b 1, X 24), 27 domains.
- 11 UI locales *(doc)*; the voice `input_language` enum covers English + 9 Indian languages (Hindi, Bengali, Punjabi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam) — Marathi is a UI locale but is not in that enum *(doc)*.

**Engineering results already measured (use cautiously)**
- Retrieval ≈ 2.7 ms average on desktop debug *(doc, 2026-09-30)*. The older "20/20 vs 8/20" claim cannot be reproduced (its questions were never saved) and is superseded by the committed 198-question set: see `EVALUATION_RESULTS.md`. Headline results: the offline evaluation found the place filter wrongly reporting "no institutes" for listed cities (gold-record hit rate 0.671 before the fix, 0.961 after, same questions, no off-place citations either way; the fix was tuned on this set, so confirm on a held-out set); spelling correction lifts misspelled-name recall from 15/20 to 20/20; alias expansion lifts abbreviation recall from 2/8 to 7/8; guardrails miss all Hinglish harm cases.
- Evaluation kit, data statement and student-study protocol now exist: `research/eval/README.md`, `DATA_STATEMENT.md`, `STUDY_PROTOCOL.md`. Still open: Gemini grounded-vs-ungrounded run (needs an API key), human verification sheets, semantic-retrieval arm, device and student studies.

**Design decisions worth writing up as contributions**
1. Model talks, phone knows: Gemini Live never sees the DB; it calls 3 tools (`route_query`, `search_careers`, `format_answer`) answered from local data.
2. Guardrail order applied to voice transcripts (safety → injection → abusive → unsafe → unsupported language → off-topic → small talk).
3. Echo-aware barge-in gate + own-echo detection (≥80% overlap with the guide's recent words) — a concrete, reproducible fix for self-interruption loops.
4. Query normalisation chain: alias expansion → spelling correction (half-cost edits for vowel / c-k / s-z / v-w) → alias expansion again; real words protected by data vocabulary + 174k-word list.
5. Coverage-aware answering: `MATCH SUMMARY` and `COVERAGE` notes make the model say "CareerPath has no institutes in Goa yet" instead of citing colleges from elsewhere.
6. Offline-first delivery for low-connectivity users (bundled 6.7 MB DB).

## 4. Suggested paper outline (framing A + C)

Working title: *CareerPath: A Grounded, Offline-First Voice and Chat Guide for Career Discovery in India*

1. **Introduction** — discovery gap; rural/tier-2–3 access; why open-ended LLM chat is not enough (reuse report's Background).
2. **Related work** — career guidance systems / recommender systems in education; retrieval-augmented generation; voice assistants in low-resource settings; Indian-language NLP; hallucination in advice domains. *(Seed list with verified sources in [RELATED_WORK.md](RELATED_WORK.md); still needs a full Scholar / ACL Anthology pass.)*
3. **System design** — hierarchical data model (Stream → Category → Sub-category → Specialization → leaf → books/institutes/sectors); offline-first architecture; the figure from the report plus a voice-turn sequence diagram (VOICE_AGENT_CONTEXT §2, §5).
4. **Data construction** — sources (NIRF 2025, UGC/ICAR/NMC/NCHMCT official lists), agent-assisted research batches, verification fields, taxonomy (groups/families/tiers), audit tooling and its findings (§5 below).
5. **Grounded retrieval and answering** — query normalisation, hybrid keyword + semantic retrieval (`gemini-embedding-001`, 768-d, cutoff 0.6, top-4), tool contract, guardrails, coverage notes.
6. **Voice interaction** — Live API session, barge-in gate, reconnect/replay, fallback model after repeated `1011` closes.
7. **Evaluation** — see §6 (this section is what you must still produce).
8. **Limitations and ethics** — see §7.
9. **Conclusion and future work** — recommendation, affordability filtering, backend proxy for the API key, accreditation data.

## 5. What your own audit says (use it in the paper as honest data-quality reporting)

From `research/audit/db_audit_2026-11-02.md` (22 checks clean, 22 with findings):
- 695 institutes have a state but no campus/place record → place filtering reaches only 231 campuses (Rajasthan 117, Madhya Pradesh 70, Uttar Pradesh 44) *(doc)*.
- 193 courses have no career-node mapping; 7,498 course links point at a non-leaf node.
- 711 institutes have no courses; 243 have no taxonomy classification.
- `institute_accreditations` is empty, so NAAC grades never display.
- Free-text `level`/`mode`/`relation` values need normalisation (142 enum-like values spelled several ways).

Coverage is **deep in three states and shallow elsewhere**. Say so plainly; it defines the scope of every claim you make.

## 6. Evaluation you still need to run (the paper stands or falls here)

| Question | Method | Data you can build from the repo |
|---|---|---|
| Does grounding reduce fabricated facts? | Ablation: same questions to (a) plain Gemini, (b) Gemini + your retrieval. Score each answer for supported / unsupported / wrong claims | 100–200 questions across: career discovery, "colleges in <place>", course level, books, rankings, fees/cut-offs (should be refused) |
| Is retrieval good? | Recall@k / MRR on a labelled set of questions → relevant nodes/institutes; compare keyword-only vs semantic-only vs hybrid; with/without spell correction + aliases | Expand the 20-question pilot to ≥150; include misspellings, Hinglish, regional-script transliterations |
| Does voice work? | Task success, turn latency, interruption/echo failure rate, reconnect rate on real devices (not only the iOS simulator, which has no AEC) | Instrument the controller; existing analytics events `ai_chat_voice_started/ended` are a start |
| Does the tree widen what students consider? (framing B) | Within-subject study: students list careers they know → use CareerPath vs search/chatbot → list again; measure new options named | 20–30 Class 11–12 students; needs ethics/consent approval from your institute |
| Is the data right? | Sample 100 institute and 100 course rows, check against the official source URL, report precision | `source_url`, `verified_at` columns already exist |

Report latency and accuracy per language separately; the app claims 11 locales, so show which ones you actually tested.

## 7. Limitations and ethics to state up front

- Gemini API key is fetched from a public URL and held in memory — a prototype threat model, not production (architecture doc says this itself).
- Gemini Live model is a preview (`v1beta`) and was intermittently failing (2026-09-30), so voice results may not be reproducible later; record the model id and dates.
- No fee, cut-off or salary data by design; the report's affordability goals (trust-run, scholarships) are not implemented.
- Content is a curated snapshot (NIRF 2025); state its date.
- Voice conversations are never stored; only Firebase analytics events. Describe this as a privacy property, and cover consent for any study participants.

## 8. Thesis vs paper vs venue

Two separate deliverables, one body of work:
- **M.Tech thesis / project report (IIT Jodhpur):** the full system, all of A + B + C material, no novelty bar. Format and deadlines come from your supervisor and the institute; confirm which stage (MTP-1/MTP-2) you are in.
- **Conference/journal paper:** one claim (A, with C as the data section), 6–10 pages, needs the §6 evaluation. Write it from the thesis chapters, not the other way round.

Venues (searched 2026-11-02; the current cycles have all closed, so plan for the next ones and re-check official pages):

| Venue | Fit | Status found |
|---|---|---|
| ACM COMPASS (computing & sustainable societies) | Best fit for the rural-access motivation | 2026 full-paper deadline was 21 Mar 2026 (conference 27–31 Jul 2026); expect a similar spring deadline for 2027 — not yet announced |
| CODS (ACM IKDD Data Science, India) | Data-resource angle (framing C) | CODS 2026 deadline was 13–20 Aug 2026 (conference 13–16 Dec 2026, Gandhinagar); 2027 not announced |
| SPELLL (speech & language tech for low-resource languages, India) | Voice + multilingual angle | 2026 deadline 3 Aug 2026 (conference 17–19 Dec 2026, Coimbatore); Springer CCIS |
| MMLow @ AACL-IJCNLP | Low-resource multimodal | 2026 deadline 10 Aug 2026 (workshop 9–10 Nov 2026) |
| CHI Late-Breaking Work or similar HCI venue | Framing B only | Not searched |

Mailing-list dates for some of these looked inconsistent, so treat them as approximate. Ask your supervisor which framing and venue he prefers before running studies.

## 9. Next steps (in order)

1. Choose framing A, B or C with your supervisor.
2. Do the literature search (20–30 papers) and add a related-work table.
3. Freeze a dataset version (DB SHA-256 is recorded in the audit) and an app version for reproducibility.
4. Build the labelled question set and run the §6 ablations.
5. Draft sections 3–6 first (they are already documented); write intro and evaluation last.
6. Fix or disclose the audit findings that affect your claims.
