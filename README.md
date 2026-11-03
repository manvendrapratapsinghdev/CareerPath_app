# CareerPath

A Flutter app (Android and iOS) that helps Indian students after Class 10 and 12 explore **streams → career paths →
books, institutes and job sectors**, with a Gemini-powered AI Guide (typed chat and realtime voice) that answers only
from the app's own data. All career content is a bundled, read-only SQLite database, so browsing works offline.

Developed as an M.Tech project (IIT Jodhpur, School of AI and Data Science).

## Run

```bash
flutter pub get
flutter run
flutter analyze && flutter test
python3 -m unittest discover -s tooling/tests      # data-pipeline and evaluation tooling
```

Architecture, the voice agent, the search pipeline and the full database schema are mapped in
[`docs/context/VOICE_AGENT_CONTEXT.md`](docs/context/VOICE_AGENT_CONTEXT.md). Project rules are in [`CLAUDE.md`](CLAUDE.md).

## Research and evaluation

| Document | What it is |
|---|---|
| [`docs/research/PAPER_GUIDE.md`](docs/research/PAPER_GUIDE.md) | how to turn this work into a paper: framings, outline, venues |
| [`paper/main.tex`](paper/main.tex) | the manuscript (build and submission checklist: [`paper/README.md`](paper/README.md)); unrun evidence is marked TODO |
| [`docs/research/HELDOUT_RESULTS.md`](docs/research/HELDOUT_RESULTS.md) | held-out retrieval evaluation (0.844) and its post-hoc diagnosis |
| [`docs/research/RELATED_WORK.md`](docs/research/RELATED_WORK.md) | literature seed list with what was verified |
| [`docs/research/EVALUATION_RESULTS.md`](docs/research/EVALUATION_RESULTS.md) | offline evaluation results, including the weaknesses found |
| [`docs/research/DATA_STATEMENT.md`](docs/research/DATA_STATEMENT.md) | datasheet for the bundled database: provenance, coverage, known problems |
| [`docs/research/STUDY_PROTOCOL.md`](docs/research/STUDY_PROTOCOL.md) | draft protocol for a student study |
| [`research/eval/README.md`](research/eval/README.md) | how to reproduce every result and what still needs a person or an API key |

## Data and licence

No licence has been chosen yet for the code or the data; see the last section of the data statement before sharing or
publishing either. The app's privacy policy is in [`CareerPath_privacy_policy.md`](CareerPath_privacy_policy.md).
