#!/usr/bin/env python3
"""Draw the paper's data figures from the committed result files, so they cannot drift from the data.

Reads the development-set and held-out retrieval results (full pipeline) and writes
paper/figures/fig_hit_by_category.pdf.

  python3 paper/make_figures.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "research/eval/results/retrieval_2026-11-03_db4dfe91.json"
HELD = ROOT / "research/eval/heldout/results/retrieval_heldout_2026-11-03.json"
OUT = ROOT / "paper/figures"

# (category key, label) in the order shown, top to bottom.
CATEGORIES = [
    ("career_name", "Career by name"),
    ("career_misspelled", "Career, misspelled"),
    ("books", "Books for a career"),
    ("hand_curated", "Hinglish / abbreviation"),
    ("course_in_place", "Course in a place"),
    ("city_colleges", "Colleges in a city"),
    ("institute_name", "Institute by name"),
    ("ranking", "NIRF rank"),
    ("state_colleges", "Colleges in a state"),
]
BLUE, ORANGE = "#1f5fa8", "#d9822b"


def hit_rates(path: Path) -> dict[str, tuple[float, int]]:
    summary = json.loads(path.read_text(encoding="utf-8"))["summary"]["full"]["by_category"]
    return {key: (float(block["hit_any"]), int(block["gold_questions"]))
            for key, block in summary.items() if "hit_any" in block}


def main() -> None:
    dev, held = hit_rates(DEV), hit_rates(HELD)
    OUT.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    height = 0.38
    for row, (key, label) in enumerate(CATEGORIES):
        y = len(CATEGORIES) - 1 - row
        for offset, data, colour in ((height / 2, dev, BLUE), (-height / 2, held, ORANGE)):
            value, n = data[key]
            ax.barh(y + offset, value, height=height, color=colour)
            ax.text(min(value + 0.015, 1.0), y + offset, f"{value:.2f} (n={n})",
                    va="center", fontsize=7)
    ax.set_yticks(range(len(CATEGORIES)))
    ax.set_yticklabels([label for _, label in reversed(CATEGORIES)], fontsize=8)
    ax.set_xlim(0, 1.28)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel("Gold record found (full pipeline)", fontsize=8)
    ax.tick_params(axis="x", labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)],
              labels=["Development set", "Held-out set"], loc="upper center",
              bbox_to_anchor=(0.45, -0.16), ncol=2, fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_hit_by_category.pdf")
    print(f"wrote {OUT / 'fig_hit_by_category.pdf'}")


if __name__ == "__main__":
    main()
