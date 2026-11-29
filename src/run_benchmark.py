"""Ask every benchmark question to a model and save the raw responses.

Usage:
  python src/run_benchmark.py --model claude
  python src/run_benchmark.py --model gpt --limit 5

Output: results/responses/<model>.jsonl  (one {"id", "response"} per line)
The run resumes: ids already in the output file are skipped.
"""

from __future__ import annotations

import argparse
import json

from dataset import ROOT, SYSTEM_PROMPT, format_prompt, load_dataset
from models import CONFIG, ask


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, choices=sorted(CONFIG["models"]))
    parser.add_argument("--limit", type=int, default=None, help="only the first N items")
    args = parser.parse_args()

    items = load_dataset()[: args.limit]
    out = ROOT / "results" / "responses" / f"{args.model}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    done = set()
    if out.exists():
        done = {json.loads(line)["id"] for line in out.read_text().splitlines() if line.strip()}

    todo = [it for it in items if it["id"] not in done]
    print(f"{args.model}: {len(todo)} to run, {len(done)} already done")
    with out.open("a", encoding="utf-8") as f:
        for i, it in enumerate(todo, 1):
            try:
                response = ask(args.model, SYSTEM_PROMPT, format_prompt(it))
            except Exception as exc:  # keep going; failed items can be re-run later
                print(f"  [{i}/{len(todo)}] {it['id']} FAILED: {exc}")
                continue
            f.write(json.dumps({"id": it["id"], "response": response}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  [{i}/{len(todo)}] {it['id']} ok")


if __name__ == "__main__":
    main()
