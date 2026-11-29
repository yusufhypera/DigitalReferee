import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dataset import format_prompt, load_dataset  # noqa: E402
from scoring import extract_answer, normalize, score_all  # noqa: E402


def test_dataset_valid():
    items = load_dataset()
    assert {i["category"] for i in items} == {"rules", "tracking", "spatial"}
    for it in items:
        assert "final answer" in format_prompt(it)


def test_extract_last_answer():
    text = "First I thought ANSWER: A\nbut actually...\n**ANSWER: B**"
    assert extract_answer(text) == "B"
    assert extract_answer("no marker here") is None


def test_normalize():
    assert normalize("B) No offence", "choice") == "B"
    assert normalize("(c)", "choice") == "C"
    assert normalize("Offside", "choice") is None
    assert normalize("9 players", "int") == "9"
    assert normalize("3 : 2", "score") == "3-2"
    assert normalize("3–2", "score") == "3-2"


def test_perfect_and_empty_runs():
    items = load_dataset()
    perfect = {i["id"]: f"Reasoning...\nANSWER: {i['answer']}" for i in items}
    _, s = score_all(items, perfect)
    assert s["accuracy"] == 100.0 and s["parse_rate"] == 100.0

    _, s = score_all(items, {})
    assert s["accuracy"] == 0.0


def test_bare_answers():
    items = load_dataset()
    bare = {i["id"]: i["answer"] for i in items}
    _, s = score_all(items, bare)
    assert s["accuracy"] == 100.0
