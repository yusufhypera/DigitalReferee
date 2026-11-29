"""Extract the final answer from a model response and score it.

Scoring is fully automatic (no LLM judge):
  choice -> letter must match
  int    -> integer must match
  score  -> HOME-AWAY must match (spaces, ':' and dash variants are accepted)
"""

from __future__ import annotations

import re
from collections import defaultdict

ANSWER_RE = re.compile(r"ANSWER\s*[:\-]\s*(.+)", re.IGNORECASE)


def extract_answer(response: str) -> str | None:
    """Return the text after the LAST 'ANSWER:' marker, or None."""
    if not response:
        return None
    matches = ANSWER_RE.findall(response)
    if not matches:
        return None
    return matches[-1].strip().strip("*`'\". ")


def normalize(raw: str | None, answer_type: str) -> str | None:
    if raw is None:
        return None
    if answer_type == "choice":
        m = re.match(r"\(?([A-Za-z])\)?(?:\W|$)", raw)
        return m.group(1).upper() if m else None
    if answer_type == "int":
        m = re.search(r"-?\d+", raw)
        return str(int(m.group())) if m else None
    if answer_type == "score":
        m = re.search(r"(\d+)\s*[-:–—]\s*(\d+)", raw)
        return f"{int(m.group(1))}-{int(m.group(2))}" if m else None
    raise ValueError(answer_type)


def score_item(item: dict, response: str | None) -> dict:
    """Score one response. Accepts a full response or a bare answer like 'B'."""
    raw = extract_answer(response or "")
    if raw is None and response and len(response.strip()) <= 10:
        raw = response.strip()  # bare answer, e.g. from the upload form
    pred = normalize(raw, item["answer_type"])
    gold = normalize(item["answer"], item["answer_type"])
    return {
        "id": item["id"],
        "category": item["category"],
        "difficulty": item.get("difficulty"),
        "gold": gold,
        "pred": pred,
        "parsed": pred is not None,
        "correct": pred == gold,
    }


def score_all(items: list[dict], responses: dict[str, str]) -> tuple[list[dict], dict]:
    """Score responses ({id: response}). Missing ids count as wrong."""
    rows = [score_item(it, responses.get(it["id"])) for it in items]
    return rows, summarize(rows)


def summarize(rows: list[dict]) -> dict:
    def acc(rs: list[dict]) -> float:
        return round(100 * sum(r["correct"] for r in rs) / len(rs), 1) if rs else 0.0

    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    return {
        "n": len(rows),
        "accuracy": acc(rows),
        "parse_rate": acc([{"correct": r["parsed"]} for r in rows]),
        "by_category": {c: acc(rs) for c, rs in sorted(by_cat.items())},
    }
