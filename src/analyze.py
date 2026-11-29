"""Score all saved responses and build tables and plots for the report.

Usage:  python src/analyze.py
Reads:  results/responses/*.jsonl
Writes: results/scores/<model>.csv        per-item results
        results/scores/summary.csv        accuracy per model and category
        results/plots/accuracy_by_category.png
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from dataset import ROOT, load_dataset
from scoring import score_all

RESP_DIR = ROOT / "results" / "responses"
SCORE_DIR = ROOT / "results" / "scores"
PLOT_DIR = ROOT / "results" / "plots"


def load_responses(path) -> dict[str, str]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {r["id"]: r["response"] for r in rows}


def main() -> None:
    items = load_dataset()
    files = sorted(p for p in RESP_DIR.glob("*.jsonl") if p.stat().st_size > 0)  # skip runs that never answered
    if not files:
        print("No responses found. Run src/run_benchmark.py first.")
        return
    SCORE_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)

    summary = []
    for path in files:
        model = path.stem
        rows, s = score_all(items, load_responses(path))
        pd.DataFrame(rows).to_csv(SCORE_DIR / f"{model}.csv", index=False)
        summary.append({
            "model": model, "overall": s["accuracy"], **s["by_category"],
            "parse_rate": s["parse_rate"], "format_rate": s["format_rate"], "empty_rate": s["empty_rate"],
        })

    df = pd.DataFrame(summary).set_index("model")
    df.to_csv(SCORE_DIR / "summary.csv")
    print(df.to_string())

    cats = [c for c in df.columns if c not in ("overall", "parse_rate", "format_rate", "empty_rate")]
    ax = df[cats + ["overall"]].plot.bar(figsize=(9, 4.5), rot=0)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Digital Referee - accuracy by category")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "accuracy_by_category.png", dpi=150)
    print(f"Saved plot to {PLOT_DIR / 'accuracy_by_category.png'}")


if __name__ == "__main__":
    main()
