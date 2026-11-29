"""Load, validate and format Digital Referee items."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "data" / "digital_referee.jsonl"

REQUIRED = {"id", "category", "prompt", "answer", "answer_type", "answer_format"}
ANSWER_TYPES = {"choice", "int", "score"}

SYSTEM_PROMPT = (
    "You are an expert football (soccer) referee. Apply the current IFAB Laws of the Game. "
    "Think step by step if needed, then give your final answer on the last line exactly as: "
    "ANSWER: <answer>"
)


def load_dataset(path: Path = DATASET_PATH) -> list[dict]:
    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    validate(items)
    return items


def validate(items: list[dict]) -> None:
    seen: set[str] = set()
    for it in items:
        missing = REQUIRED - it.keys()
        if missing:
            raise ValueError(f"{it.get('id', '?')}: missing fields {missing}")
        if it["id"] in seen:
            raise ValueError(f"duplicate id {it['id']}")
        seen.add(it["id"])
        if it["answer_type"] not in ANSWER_TYPES:
            raise ValueError(f"{it['id']}: unknown answer_type {it['answer_type']}")
        if it["answer_type"] == "choice" and it["answer"] not in (it.get("choices") or {}):
            raise ValueError(f"{it['id']}: answer {it['answer']} is not one of the choices")


def format_prompt(item: dict) -> str:
    parts = [item["prompt"]]
    if item.get("choices"):
        parts.append("\n".join(f"{k}) {v}" for k, v in item["choices"].items()))
    parts.append(f"Give your final answer as {item['answer_format']}.")
    return "\n\n".join(parts)


if __name__ == "__main__":
    data = load_dataset()
    from collections import Counter

    print(f"{len(data)} items OK")
    print(Counter(d["category"] for d in data))
