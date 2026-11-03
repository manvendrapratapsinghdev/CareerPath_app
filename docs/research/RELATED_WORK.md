# Related work for the CareerPath paper — research report

*Generated: 2026-11-02 | 8 search queries, 8 sources opened (2 read to page 6, 6 abstract pages), ~30 more seen only as search snippets | Confidence: medium*

Read-level key: **[read]** = I read the paper text; **[abstract]** = I read the abstract page; **[snippet]** = search-result summary only, so **verify before citing**.
No Firecrawl/Exa tools were available; this used web search and fetch only. Several arXiv IDs begin 26xx (2026 postings); I confirmed 2608.06027 only.

## Executive summary

Three bodies of work surround CareerPath, and none covers your combination. RAG chatbots for student advising exist, and the closest career one is small and English-only. Indian career-guidance systems exist but are online, recommender-style, and lightly evaluated. Voice agents for low-literacy Indian users exist but target forms and farming, not careers or colleges. I found **no paper that combines an offline-first curated Indian institution and career knowledge base with a tool-grounded voice agent**, and none on LLM-agent verification of Indian institution data. That gap is your claim, but it only counts once you evaluate it, because the nearest papers all report evaluations you currently lack.

## 1. RAG chatbots for student career and academic guidance

- **Tolegen, "RAG for AI-Powered Career Guidance in High Schools: A Pilot Study", NHSJS, Oct 2025 [read].** Curated knowledge base (20 PDFs plus structured files, filtered to English 2015–2025), all-MiniLM-L6-v2 embeddings, LLaMA-3-8B-Instruct, Streamlit UI. Evaluated on **100 synthetic student queries** scored by **GPT-4 as judge**, plus ratings from **25 students in one 12th-grade class**. RAG beat the base model on all six metrics (e.g. empathy 7.21 → 8.41, faithfulness 8.83 → 9.43); gains correlated with context relevance (r = 0.72 overall). Authors say the system is now piloted in over 20 Kazakhstan schools. *Weaknesses to note:* LLM-judge circularity (acknowledged), synthetic queries, a single class, no IRB, English-only, and a student-run journal venue. *Use:* the closest direct precedent and a template for your ablation, but your evaluation should be stronger.
- **Uni-Mate (Univ. of Trento, CLiC-it 2025) [snippet]**, RAG for high-school academic guidance with automated plus blinded human evaluation. **Skoolie (Lund Univ. master's thesis, 2026) [snippet]**, RAG chatbot for programme exploration, evaluated with students and career counsellors. Verify both before citing.

## 2. Career guidance systems for Indian students

- **Vastha et al., "CareerAstra: An AI-Powered Hybrid Recommendation System for Career Guidance of Indian Students", ISSF 2026, Atlantis Highlights in Intelligent Systems 16 [read, first 6 pages].** React + Flask + PostgreSQL; fuses ML and LLM scores 70/30; cognitive assessment via Gemini; entrance-exam and scholarship databases. Reports a pilot with **50 users** with "very strong" match and under 10 s generation time (self-reported; I did not read the results section). Cites the same rural/semi-urban counselling gap you do. *Difference from CareerPath:* online, profile-based recommendation, no voice, no offline use, no hallucination evaluation reported.
- **MindCraft (arXiv 2502.05826) [snippet]**, AI mentorship for rural India; **IRJET offline multilingual career kiosk [snippet]**; **India Literacy Project WhatsApp career chatbot [snippet]**, self-reported reach of roughly 200,000 students; **Punjab AI career-guidance labs in 25 government schools [snippet]**, news report. Reach figures do not show improved decisions.
- **Claim that only about 10% of students receive professional guidance [snippet]**, from a 2025 news report quoted on a consultancy site. Needs a primary source before it goes in an introduction.

## 3. Does grounding reduce hallucination?

- **Huang et al., "A Survey on Hallucination in Large Language Models: Principles, Taxonomy, Challenges, and Open Questions", arXiv 2311.05232 (2023, rev. 2024) [abstract].** Treats retrieval augmentation as a mitigation and explicitly examines its limits. It does **not** say RAG solves hallucination, so word your claim as "reduces", not "eliminates".
- **Groundedness in retrieval-augmented long-form generation, NAACL 2024 Findings [snippet]**: checks whether generated sentences are supported by retrieved passages; concludes better mechanisms are needed. Fetch before citing.
- Two figures found online ("up to 30%" and "over 60%" fewer hallucinations) came from a summary site and a vendor blog. **Do not cite them.**

## 4. Indian-language retrieval and RAG benchmarks

- **Prasanjith, More, Kunchukuttan, Dabre, "IndicRAGSuite", arXiv 2506.01615 (June 2025, marked WIP) [abstract].** IndicMSMarco: 1,000 manually translated MS MARCO queries covering 13 Indian languages for retrieval and generation evaluation; training data from 19 Wikipedias. *Use:* a source for evaluating retrieval across languages and for motivating why English-only evaluation is not enough. It is general web QA, not career or institution advice.
- **Hindi-BEIR, NAACL 2025 [snippet]**: Hindi retrieval benchmark (15 datasets, 7 tasks). Verify before citing.

## 5. Voice interfaces for low-literacy users in India

- **Dalmia, Midha, Doshi, "FormBharo", arXiv 2608.06027, 6 Aug 2026 [abstract].** Hindi voice agent for enrolling mothers in an NGO health programme, pairing an LLM with rule-based validation. Releases FormVoiceAgentBench (3,760 multi-turn tests, 960 simulated calls, human-recorded Hindi audio). **Form completion drops by up to about 41 points when models see real-speech transcripts instead of clean ones**, and strong component accuracy (99.8% turn extraction) did not predict end-to-end ranking. *Use:* the best argument for evaluating your voice agent end to end on real speech, not typed questions.
- **Patel, Chittamuru, Jain, Dave, Parikh, "Avaaj Otalo: A Field Study of an Interactive Voice Forum for Small Farmers in Rural India", CHI 2010, pp. 733–742 [search summary, 2026-11-03]**, 51 Gujarati farmers over a seven-month pilot; menu navigation was readily learned and users preferred numeric input over speech (an earlier note here said speech beat touch-tone; that was wrong for this paper). **Prabodhini vs myScheme form app (2025), 15 low-income participants [snippet]**, conversational design fitted users' mental models better. **VideoKheti, CHI 2013 [snippet]**: a multimodal design that did not remove all obstacles. Confirm titles, years and venues from the primary papers.

## 6. Barge-in, echo and full-duplex voice

- Sources agree that acoustic echo cancellation plus a semantic or neural voice-activity detector separates real interruptions from self-interruption **[snippet only]**: a modular full-duplex pipeline (arXiv 2502.14145), SALMONN-omni (arXiv 2505.17060), and vendor blogs. Percentage improvements quoted by vendors are unverified. I did not read these. *Use:* position your echo gate and own-echo check against this literature, and cite primary papers only after reading them.

## 7. LLM agents for building and verifying web-sourced datasets

- **Berkane, Charpignon, Majumder, "LLM-Based Web Data Collection for Research Dataset Creation", Findings of EMNLP 2025, pp. 12610–12622 [abstract].** Human-in-the-loop pipeline with techniques to mitigate search-engine bias and hallucination; abstract gives no metrics.
- **Vallabhaneni, Berkane, Majumder, "The AI Committee", arXiv 2512.21481, Dec 2025 [abstract].** Multi-agent validation and remediation of web-sourced data; reports completeness up to 78.7% and precision up to 100%, and states that LLM web agents often hallucinate or omit values. *Use:* direct support for measuring your agent-verified institute and course rows instead of assuming they are correct.
- **DataParasite, arXiv 2601.02578 [snippet]**: entity-level parallel searches with human verification for unresolved cases. None of these is about Indian institutions; see gaps.

## 8. Existing Indian career and college portals (not yet compared hands-on)

Search snippets only, so treat as leads: the government [National Career Service](https://dge.gov.in/dge/sites/default/files/2022-10/NCS-E-Newsletter_January_2020.pdf)
(jobseeker, counselling and self-assessment services; newsletter source), [Careers360](https://www.careers360.com/question-i-want-free-career-counselling)
(exam, college and course information, college comparison, counselling sessions), Shiksha (paid counselling and listings per a
competitor's page, so a biased source), and a free CBSE / UNICEF India / iDreamCareer career portal.
I found no independent head-to-head study of them. **To do before claiming a difference:** use each product yourself and fill one
table (offline use, languages, voice, free vs paid, institute coverage, whether answers cite sources, data currency, free counselling
terms). A comparison from marketing pages would not survive review.

## Gaps and where CareerPath can claim novelty

| Gap found | CareerPath's candidate claim | What you must show |
| --- | --- | --- |
| No offline-first, tool-grounded voice agent for Indian career and college questions | Model never sees the database; answers come from on-device records with coverage notes | Grounded vs ungrounded ablation on real speech |
| Career RAG pilots are English, synthetic-query, LLM-judged | Multilingual, misspelling and Hinglish-robust retrieval | Labelled query set; per-language results; human-rated subset |
| Indian career tools are online recommenders | Offline-first for low connectivity | Latency and size numbers; device tests |
| No published verified Indian institution taxonomy built with LLM agents | Reproducible pipeline plus audit | Human-checked precision on a sample |

## Quality caveats on this review

- This is a seed list, not a systematic review. The top 8 sources are the ones I opened; the rest need reading.
- Several results came from arXiv postings dated mid-2026 and from a high-school journal; weigh venue quality when choosing what to cite.
- I found nothing on Indian institution knowledge bases built with LLM agents, but my searches were few. Run Google Scholar and ACL Anthology searches before claiming the gap.

## Sources

1. [RAG for AI-Powered Career Guidance in High Schools: A Pilot Study](https://nhsjs.com/wp-content/uploads/2025/10/RAG-for-AI-Powered-Career-Guidance-in-High-Schools-A-Pilot-Study.pdf)
2. [CareerAstra (ISSF 2026)](https://www.atlantis-press.com/article/126025091.pdf)
3. [A Survey on Hallucination in Large Language Models](https://arxiv.org/abs/2311.05232)
4. [IndicRAGSuite](https://arxiv.org/abs/2506.01615)
5. [FormBharo](https://arxiv.org/abs/2608.06027)
6. [LLM-Based Web Data Collection for Research Dataset Creation](https://aclanthology.org/2025.findings-emnlp.674/)
7. [The AI Committee](https://arxiv.org/abs/2512.21481)
8. Snippet-only leads: [Hindi-BEIR](https://arxiv.org/html/2409.05401v2), [full-duplex pipeline](https://arxiv.org/html/2502.14145v2), [SALMONN-omni](https://arxiv.org/html/2505.17060v1), [Avaaj Otalo PDF](https://hci.stanford.edu/publications/2009/chi2009_patel.pdf), [MindCraft](https://arxiv.org/html/2502.05826v1), [Uni-Mate record](https://iris.unitn.it/handle/11572/469034), [DataParasite](https://arxiv.org/pdf/2601.02578)
