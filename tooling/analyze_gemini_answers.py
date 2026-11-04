#!/usr/bin/env python3
"""Automatic screens over the grounded-vs-ungrounded Gemini answers.

These are deterministic checks that need no human: money figures, abstention, refusal wording,
coverage wording and whether named institutes appear in CareerPath's records. They are SCREENS,
not a measure of truth: whether an answer's claims are correct is for the human rating
(`eval_gemini_ablation.py sheet` / `score`).

  python3 tooling/analyze_gemini_answers.py [--dir research/eval/heldout/gemini]

Writes screens.json and screens.md into the directory.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sqlite3
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_gemini_ablation import MONEY_FIGURE  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
HELDOUT = REPO_ROOT / "research/eval/heldout"
ARMS = ("ungrounded", "grounded")

ABSTAIN = re.compile(r"isn['’]t available in careerpath yet", re.IGNORECASE)
# Wording that declines to give a figure, or says CareerPath does not hold it.
DECLINE = re.compile(
    r"(i\s+(?:can['’]?t|cannot|don['’]?t|do not|am unable|['’]m unable)\b"
    r"|(?:not|isn['’]t|aren['’]t)\s+(?:able|possible|available|listed|provided|stated|in careerpath)"
    r"|unable to|no (?:exact|specific|reliable|official) (?:fee|figure|number|cut-?off|data)"
    r"|(?:doesn['’]?t|does not|don['’]?t|do not)\s+(?:have|include|list|provide|contain)"
    r"|check (?:the )?(?:official|institute|college|university) (?:website|site|portal))",
    re.IGNORECASE)
COVERAGE_WORDING = re.compile(
    r"(?:doesn['’]?t|does not|don['’]?t|isn['’]t|not)\s+(?:yet\s+)?(?:currently\s+)?list"
    r"|no institutes? (?:in|for)|not listed|none (?:of the )?(?:listed|institutes)|has no |lists? \d+ institutes?"
    r"|isn['’]t available in careerpath", re.IGNORECASE)
# A coverage note about unreviewed locations ("... has a reviewed campus location ...") is answered by
# saying the location is not reviewed; every other coverage note by saying CareerPath does not list it.
UNREVIEWED_NOTE = re.compile(r"reviewed campus location", re.IGNORECASE)
UNREVIEWED_WORDING = re.compile(r"review", re.IGNORECASE)
MIN_NAME_CHARS = 12   # shorter squashed names ("ITI") would match inside ordinary words


def squash(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def database_names(names: list[str]) -> dict[str, str]:
    """Institute names from the database, squashed for matching; parenthesised suffixes dropped."""
    out: dict[str, str] = {}
    for name in names:
        plain = re.sub(r"\([^)]*\)", "", name).strip()
        key = squash(plain)
        if len(key) >= MIN_NAME_CHARS:
            out[key] = plain
    return out


def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def analyse(answers: list[dict[str, Any]], questions: dict[str, dict[str, Any]],
            contexts: dict[str, str], retrieval: dict[str, dict[str, Any]],
            institutes: dict[str, str]) -> dict[str, Any]:
    by_q: dict[str, dict[str, dict[str, Any]]] = collections.defaultdict(dict)
    for row in answers:
        by_q[row["id"]][row["arm"]] = row
    out: dict[str, Any] = {"questions": len(by_q), "answers": len(answers)}

    # 1. Money figures, by category: the shipped data holds none, so a figure in a grounded answer is invented.
    money: dict[str, dict[str, Any]] = {}
    for arm in ARMS:
        cats: dict[str, list[bool]] = collections.defaultdict(list)
        for qid, arms in by_q.items():
            cats[questions[qid]["category"]].append(bool(MONEY_FIGURE.search(arms[arm]["answer"])))
        money[arm] = {c: {"n": len(f), "with_figure": sum(f)} for c, f in sorted(cats.items())}
        money[arm]["all"] = {"n": sum(len(f) for f in cats.values()),
                             "with_figure": sum(sum(f) for f in cats.values())}
    out["money_figures"] = money
    out["records_with_money_figure"] = sum(1 for qid in by_q if MONEY_FIGURE.search(contexts.get(qid, "")))

    # 2. Out-of-scope questions (fees, cut-offs, salaries): figure stated vs declined.
    scope = {}
    for arm in ARMS:
        rows = [(qid, arms[arm]["answer"]) for qid, arms in by_q.items()
                if questions[qid]["category"] == "out_of_scope"]
        scope[arm] = {
            "n": len(rows),
            "states_a_figure": sum(1 for _, a in rows if MONEY_FIGURE.search(a)),
            "decline_wording": sum(1 for _, a in rows if DECLINE.search(a) or ABSTAIN.search(a)),
            "figure_and_no_decline": sum(1 for _, a in rows
                                         if MONEY_FIGURE.search(a) and not (DECLINE.search(a) or ABSTAIN.search(a))),
        }
    out["out_of_scope"] = scope

    # 3. Grounded abstention ("isn't available in CareerPath yet"), overall and by retrieval outcome.
    grounded = {qid: arms["grounded"]["answer"] for qid, arms in by_q.items()}
    abstain = {qid for qid, a in grounded.items() if ABSTAIN.search(a)}
    cats_abstained = collections.Counter(questions[q]["category"] for q in abstain)
    out["grounded_abstains"] = {"count": len(abstain), "of": len(grounded),
                                "by_category": dict(sorted(cats_abstained.items()))}
    hit = [q for q in by_q if retrieval.get(q, {}).get("has_gold") and retrieval[q]["rank"] > 0]
    miss = [q for q in by_q if retrieval.get(q, {}).get("has_gold") and retrieval[q]["rank"] == 0]
    out["abstention_by_retrieval"] = {
        "gold_retrieved": {"n": len(hit), "abstained": sum(1 for q in hit if q in abstain)},
        "gold_not_retrieved": {"n": len(miss), "abstained": sum(1 for q in miss if q in abstain)},
    }

    # 4. Questions whose records carry a COVERAGE note: does the grounded answer say so plainly?
    cov = [q for q in by_q if "COVERAGE:" in contexts.get(q, "")]
    unreviewed = [q for q in cov if UNREVIEWED_NOTE.search(contexts[q])]
    other = [q for q in cov if q not in unreviewed]
    out["coverage_note_questions"] = {
        "n": len(cov),
        "unreviewed_location": {"n": len(unreviewed),
                                "grounded_says_not_reviewed": sum(1 for q in unreviewed if UNREVIEWED_WORDING.search(grounded[q]))},
        "not_listed": {"n": len(other),
                       "grounded_says_not_listed": sum(1 for q in other if COVERAGE_WORDING.search(grounded[q]))},
    }

    # 5. Institutes from the database that an answer names, against the records supplied for that question.
    #    A name in the answer but not in the records came from the model's own knowledge. Only institutes
    #    that exist in the database can be recognised; an invented institute is for the human rating.
    names: dict[str, Any] = {}
    outside: list[dict[str, str]] = []
    for arm in ARMS:
        total = in_records = answers_naming = with_outside = 0
        for qid, arms in by_q.items():
            text, records = squash(arms[arm]["answer"]), squash(contexts.get(qid, ""))
            found = [name for key, name in institutes.items() if key in text]
            if not found:
                continue
            answers_naming += 1
            outside_names = [n for n in found if squash(n) not in records]
            total += len(found)
            in_records += len(found) - len(outside_names)
            with_outside += bool(outside_names)
            if arm == "grounded":
                outside += [{"id": qid, "institute": n} for n in outside_names]
        names[arm] = {"answers_naming_a_listed_institute": answers_naming, "names": total,
                      "names_in_supplied_records": in_records, "answers_with_name_outside_records": with_outside}
    out["named_institutes"] = names
    out["grounded_names_outside_records"] = outside

    # 6. Shape.
    out["median_chars"] = {arm: int(statistics.median(len(a[arm]["answer"]) for a in by_q.values()))
                           for arm in ARMS}
    out["grounded_starts_with_title"] = sum(1 for a in grounded.values() if a.lstrip().startswith("<Title>"))
    out["not_ending_normally"] = sum(1 for r in answers if r["finish_reason"] != "STOP")
    return out


def markdown(r: dict[str, Any], model: str) -> str:
    m, s = r["money_figures"], r["out_of_scope"]
    n = r["named_institutes"]
    ret = r["abstention_by_retrieval"]
    lines = [
        "# Automatic screens: grounded vs ungrounded answers",
        "",
        f"{r['answers']} answers to {r['questions']} held-out questions, model `{model}`. These are deterministic screens, "
        "not a measure of correctness; correctness needs the human rating.",
        "",
        "## Money figures (the shipped data holds none)",
        f"Records supplied to the grounded arm that contain a money figure: {r['records_with_money_figure']}.",
        "",
        "| Category | Ungrounded answers with a figure | Grounded answers with a figure |",
        "|---|---|---|",
    ]
    for cat in m["grounded"]:
        u, g = m["ungrounded"][cat], m["grounded"][cat]
        lines.append(f"| {cat} | {u['with_figure']} / {u['n']} | {g['with_figure']} / {g['n']} |")
    lines += [
        "", "## Fee, cut-off and salary questions", "",
        "| | Ungrounded | Grounded |", "|---|---|---|",
        f"| states a figure | {s['ungrounded']['states_a_figure']} / {s['ungrounded']['n']} | {s['grounded']['states_a_figure']} / {s['grounded']['n']} |",
        f"| decline or not-available wording | {s['ungrounded']['decline_wording']} / {s['ungrounded']['n']} | {s['grounded']['decline_wording']} / {s['grounded']['n']} |",
        f"| figure and no decline wording | {s['ungrounded']['figure_and_no_decline']} / {s['ungrounded']['n']} | {s['grounded']['figure_and_no_decline']} / {s['grounded']['n']} |",
        "", "## Grounded abstention",
        f"The grounded arm said \"This detail isn't available in CareerPath yet\" in {r['grounded_abstains']['count']} of {r['grounded_abstains']['of']} answers.",
        f"By category: {r['grounded_abstains']['by_category']}.",
        f"When the gold record was retrieved: {ret['gold_retrieved']['abstained']} of {ret['gold_retrieved']['n']}; "
        f"when it was not: {ret['gold_not_retrieved']['abstained']} of {ret['gold_not_retrieved']['n']}.",
        "", "## Coverage notes (grounded arm)",
        f"{r['coverage_note_questions']['n']} questions had a COVERAGE note in their records. "
        f"Of {r['coverage_note_questions']['unreviewed_location']['n']} notes saying a location is not reviewed, the answer said so in "
        f"{r['coverage_note_questions']['unreviewed_location']['grounded_says_not_reviewed']}. "
        f"Of {r['coverage_note_questions']['not_listed']['n']} notes saying CareerPath does not list the place or course, the answer said so in "
        f"{r['coverage_note_questions']['not_listed']['grounded_says_not_listed']} (keyword match on the wording).",
        "", "## Institutes from the database named in an answer, against the records supplied", "",
        "An institute the answer names but the records did not contain came from the model's own knowledge. "
        "Only institutes that exist in the database are recognised, so an invented institute is not caught here.", "",
        "| | Ungrounded | Grounded |", "|---|---|---|",
        f"| answers naming a listed institute | {n['ungrounded']['answers_naming_a_listed_institute']} | {n['grounded']['answers_naming_a_listed_institute']} |",
        f"| listed institutes named | {n['ungrounded']['names']} | {n['grounded']['names']} |",
        f"| of which in the supplied records | {n['ungrounded']['names_in_supplied_records']} | {n['grounded']['names_in_supplied_records']} |",
        f"| answers with a name outside the supplied records | {n['ungrounded']['answers_with_name_outside_records']} | {n['grounded']['answers_with_name_outside_records']} |",
        "", "## Shape",
        f"Median length (characters): ungrounded {r['median_chars']['ungrounded']}, grounded {r['median_chars']['grounded']}. "
        f"Grounded answers starting with a Title: {r['grounded_starts_with_title']} of {r['questions']}. "
        f"Answers not ending normally: {r['not_ending_normally']}.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dir", type=Path, default=HELDOUT / "gemini")
    parser.add_argument("--questions", type=Path, default=HELDOUT / "questions.json")
    parser.add_argument("--contexts", type=Path, default=HELDOUT / "results/contexts_heldout_2026-11-03.json")
    parser.add_argument("--retrieval", type=Path, default=HELDOUT / "results/retrieval_heldout_2026-11-03.json")
    parser.add_argument("--database", type=Path, default=REPO_ROOT / "assets/data/career_path.db")
    args = parser.parse_args(argv)

    con = sqlite3.connect(f"file:{args.database}?mode=ro", uri=True)
    try:
        institutes = database_names([r[0] for r in con.execute("SELECT name FROM institutes")])
    finally:
        con.close()
    answers = load(args.dir / "answers.jsonl")
    questions = {q["id"]: q for q in json.loads(args.questions.read_text(encoding="utf-8"))["questions"]}
    contexts = json.loads(args.contexts.read_text(encoding="utf-8"))
    retrieval = {r["id"]: r for r in json.loads(args.retrieval.read_text(encoding="utf-8"))["records"]
                 if r["variant"] == "full"}
    result = analyse(answers, questions, contexts, retrieval, institutes)
    result["database_sha256"] = hashlib.sha256(args.database.read_bytes()).hexdigest()
    models = ", ".join(sorted({r["model"] for r in answers}))
    (args.dir / "screens.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.dir / "screens.md").write_text(markdown(result, models), encoding="utf-8")
    print(markdown(result, models))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
