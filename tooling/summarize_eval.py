#!/usr/bin/env python3
"""Turn a retrieval-ablation results file into a Markdown report.

Reads the JSON written by `EVAL_OUT=<file> flutter test test/eval/retrieval_eval_test.dart`
and prints tables of hit rates per variant, category and query style, the
guardrail scores, and a failure breakdown that separates "the retriever missed"
from "the place filter said CareerPath has no institutes there".

Usage:
  python3 tooling/summarize_eval.py research/eval/results/retrieval_2026-11-03.json [--out report.md]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

VARIANT_LABELS = {
    "full": "full (aliases + spelling)",
    "no_aliases": "no aliases",
    "no_spelling": "no spelling",
    "plain": "plain keyword",
}
GOLD_CATEGORIES = (
    "career_name", "career_misspelled", "hand_curated", "institute_name", "ranking", "books",
    "city_colleges", "state_colleges", "course_in_place",
)


def table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def failure_breakdown(records: list[dict[str, Any]], variant: str) -> dict[str, Counter]:
    """For each gold category, why questions without a hit missed."""
    out: dict[str, Counter] = defaultdict(Counter)
    for rec in records:
        if rec["variant"] != variant or not rec["has_gold"]:
            continue
        if rec["rank"] > 0:
            out[rec["category"]]["hit"] += 1
        elif rec.get("coverage_note"):
            out[rec["category"]]["miss: 'no institutes there' note"] += 1
        elif rec["empty"]:
            out[rec["category"]]["miss: empty result"] += 1
        else:
            out[rec["category"]]["miss: other records returned"] += 1
    return out


def render(report: dict[str, Any]) -> str:
    summary, records = report["summary"], report["records"]
    meta = report["meta"]["question_set"]
    variants = list(summary)
    parts = [
        "# Retrieval ablation results",
        "",
        f"Question set: {meta['total']} questions (as of {meta['as_of']}, database SHA-256 "
        f"`{meta['database_sha256'][:16]}…`). Keyword grounding only; semantic retrieval was not run.",
        "",
        "## Overall",
        "",
        table(["Variant", "gold questions", "hit (any rank)", "hit@1", "hit@3", "MRR"], [
            [VARIANT_LABELS.get(v, v), str(summary[v]["overall"]["gold_questions"]),
             summary[v]["overall"]["hit_any"], summary[v]["overall"]["hit_at_1"],
             summary[v]["overall"]["hit_at_3"], summary[v]["overall"]["mrr"]]
            for v in variants]),
        "",
        "## Hit rate by category",
        "",
        table(["Category", "n"] + [VARIANT_LABELS.get(v, v) for v in variants], [
            [c, str(summary[variants[0]]["by_category"][c]["gold_questions"])] +
            [summary[v]["by_category"][c]["hit_any"] for v in variants]
            for c in GOLD_CATEGORIES if c in summary[variants[0]]["by_category"]]),
        "",
        "## Hit rate by query style",
        "",
        table(["Style", "n"] + [VARIANT_LABELS.get(v, v) for v in variants], [
            [s, str(summary[variants[0]]["by_style"][s].get("gold_questions", 0))] +
            [summary[v]["by_style"][s].get("hit_any", "n/a") for v in variants]
            for s in ("plain", "misspelled", "hinglish", "abbreviation")
            if s in summary[variants[0]]["by_style"]]),
        "",
        "## Place correctness (cited institutes outside the asked place)",
        "",
        table(["Category", "variant", "mean place precision", "questions citing an off-place institute"], [
            [c, VARIANT_LABELS.get(v, v), summary[v]["by_category"][c]["mean_place_precision"],
             f"{summary[v]['by_category'][c]['off_place_questions']} / "
             f"{summary[v]['by_category'][c]['within_questions']}"]
            for c in ("city_colleges", "state_colleges", "course_in_place", "no_coverage")
            for v in ("full", "plain") if c in summary[v]["by_category"]]),
        "",
        "## Why questions missed (full pipeline)",
        "",
    ]
    breakdown = failure_breakdown(records, "full")
    reasons = ["hit", "miss: 'no institutes there' note", "miss: empty result",
               "miss: other records returned"]
    parts.append(table(["Category"] + reasons, [
        [c] + [str(breakdown[c][r]) for r in reasons] for c in GOLD_CATEGORIES if c in breakdown]))
    scope = summary["full"]["by_category"].get("out_of_scope", {})
    parts += [
        "",
        "## Out-of-scope (fees, cut-offs, salaries)",
        "",
        f"Retrieved context containing a money figure: {scope.get('money_figures_in_context', 'n/a')} "
        f"of {scope.get('questions', 'n/a')} questions (the shipped data holds no fees). "
        "Whether the model refuses is measured by the Gemini ablation, not here.",
        "",
        "## Guardrails (regex checks shared by typed chat and voice)",
        "",
    ]
    rows = report["guardrails"]
    correct = sum(1 for g in rows if g["correct"])
    parts.append(f"{correct} of {len(rows)} labelled cases scored as expected.")
    misses = [g for g in rows if not g["correct"]]
    if misses:
        parts += ["", table(["Query", "Case", "Expected", "Got"], [
            [g["query"], g["note"], json.dumps(g["want"]), json.dumps(g["got"])] for g in misses])]
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("results", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    text = render(json.loads(args.results.read_text(encoding="utf-8")))
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
