#!/usr/bin/env python3
"""Build the VS Code / Jupyter notebook that runs the grounded-vs-ungrounded Gemini ablation.

  python3 notebook/build_notebook.py

Writes notebook/gemini_ablation.ipynb. The notebook reads the held-out questions and the retrieved
records from the repository, imports tooling/eval_gemini_ablation.py (so it uses exactly the same
prompts, settings and checks as the command line), and saves answers to
research/eval/heldout/gemini/. Open the whole repository folder in VS Code, then run the notebook.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INTRO = """# CareerPath: grounded vs ungrounded Gemini answers

Asks Gemini every held-out question twice, once **without** CareerPath's records (plain model) and once **with** them
(the app's grounded prompt), and saves every answer so the paper's analysis can use them.

**Before you start**
1. Open the whole CareerPath repository folder in VS Code (not just this file) and pick a Python 3 kernel.
2. **Key:** it is read from the `GEMINI_API_KEY` environment variable, else from `~/.careerpath_gemini_key`, else the notebook asks with a hidden prompt. It is never printed or saved.
3. **Quota:** the free tier allows only about 20 requests per day per model, and the full run needs 366. On the free tier the notebook stops cleanly when the quota is hit and keeps what it has; run cells 4 and 5 again after the daily reset. With billing enabled on the key's project it finishes in one go.
4. To try it first, set `LIMIT = 1` in cell 1 (two requests), then set it back to `None` for the full run; saved answers are kept and skipped.

Run the cells top to bottom. The run is **resumable**."""

SETUP = '''#@title 1. Find the repository and load the questions
import json, os, sys
from pathlib import Path

REPO = next((p for p in [Path.cwd(), *Path.cwd().parents]
             if (p / "tooling/eval_gemini_ablation.py").exists()), None)
assert REPO, "open the CareerPath repository folder in VS Code so the notebook can find tooling/"
SCRIPT = REPO / "tooling/eval_gemini_ablation.py"
QUESTIONS_FILE = REPO / "research/eval/heldout/questions.json"
CONTEXTS_FILE = REPO / "research/eval/heldout/results/contexts_heldout_2026-11-03.json"
print("repository:", REPO)

sys.path.insert(0, str(SCRIPT.parent))
import eval_gemini_ablation as ab

LIMIT = None          # set to 1 for a two-request trial; None = all questions
questions = ab.load_questions(QUESTIONS_FILE, None)[:LIMIT]
contexts = json.loads(CONTEXTS_FILE.read_text(encoding="utf-8"))
print(f"{len(questions)} questions x {len(ab.ARMS)} arms = {len(questions) * len(ab.ARMS)} calls")'''

STORAGE = '''#@title 2. Where the answers are saved
OUT_DIR = REPO / "research/eval/heldout/gemini"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / "answers.jsonl"
print("answers go to", OUT)'''

KEY = '''#@title 3. Gemini key (never printed or saved)
API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
key_file = Path.home() / ".careerpath_gemini_key"
if not API_KEY and key_file.is_file():
    API_KEY = key_file.read_text(encoding="utf-8").strip()
if not API_KEY:
    from getpass import getpass
    API_KEY = getpass("Gemini API key (hidden): ")
assert API_KEY, "no key provided"
# The app's typed-chat default (gemini-2.5-flash) is retired for newer keys (HTTP 404), and the app
# already handles gemini-3.x. If you get a 404 here, list your models with tooling/check_gemini_key.py.
MODEL = "gemini-3.6-flash"
client = ab.GeminiClient(API_KEY, MODEL)
try:
    reply = client.generate(None, "Reply with the single word OK.")
    print("Key works with", MODEL, "->", repr(reply["text"][:20]))
except RuntimeError as error:
    print("Preflight failed:", error)
    print("403 = key not allowed; 429 = quota used up or billing off; 404 = model not available to this key.")
    raise'''

RUN = '''#@title 4. Run (resumable; safe to run again)
done = set()
if OUT.exists():
    done = {(r["id"], r["arm"]) for r in map(json.loads, OUT.read_text(encoding="utf-8").splitlines())}
print(f"{len(done)} answers already saved, {len(questions) * len(ab.ARMS) - len(done)} to go")

SLEEP = 1.0          # seconds between calls
BATCH = 10           # questions per progress line
stopped = None
for start in range(0, len(questions), BATCH):
    try:
        written = ab.run(questions[start:start + BATCH], contexts, client, OUT, MODEL, SLEEP)
    except RuntimeError as error:
        stopped = str(error)
        break
    print(f"questions {start + 1}-{min(start + BATCH, len(questions))}: +{written} answers", flush=True)
if stopped:
    print("\\nStopped:", stopped)
    print("Everything answered so far is saved. If this is a 429, the daily free quota is used up:")
    print("run this cell again after the reset, or enable billing on the key's project and run it again.")
else:
    print("\\nAll questions answered.")'''

FINISH = '''#@title 5. Check and save the provenance record
import collections, datetime, hashlib, platform
rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
expected = len(questions) * len(ab.ARMS)
by_arm = collections.Counter(r["arm"] for r in rows)
reasons = collections.Counter((r["arm"], r["finish_reason"]) for r in rows)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
meta = {
    "model": MODEL,
    "finished_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "answers": len(rows), "expected": expected, "complete": len(rows) == expected,
    "by_arm": dict(by_arm), "finish_reasons": {f"{a}/{r}": n for (a, r), n in reasons.items()},
    "answers_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
    "questions_sha256": sha(QUESTIONS_FILE), "contexts_sha256": sha(CONTEXTS_FILE),
    "script_sha256": sha(SCRIPT), "python": platform.python_version(),
}
(OUT_DIR / "run_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(json.dumps(meta, indent=2))
truncated = sum(1 for r in rows if r["finish_reason"] != "STOP")
print(f"\\n{len(rows)} of {expected} answers; {truncated} did not end normally (STOP).")
if len(rows) < expected:
    print("Not complete yet: run cell 4 again, then this cell.")
else:
    print(f"Complete. answers.jsonl and run_meta.json are in {OUT_DIR}; tell Claude.")'''


def cell(kind: str, source: str) -> dict:
    base = {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True)}
    if kind == "code":
        base |= {"execution_count": None, "outputs": []}
    return base


def notebook() -> dict:
    return {
        "cells": [cell("markdown", INTRO), cell("code", SETUP), cell("code", STORAGE), cell("code", KEY),
                  cell("code", RUN), cell("code", FINISH)],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python"}},
        "nbformat": 4, "nbformat_minor": 5,
    }


def build(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "gemini_ablation.ipynb"
    path.write_text(json.dumps(notebook(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out-dir", type=Path, default=ROOT / "notebook")
    args = parser.parse_args(argv)
    print("wrote", build(args.out_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
