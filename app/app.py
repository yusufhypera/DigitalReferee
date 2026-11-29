"""Gradio app: browse the benchmark and score uploaded model responses.

Run locally:   python app/app.py
Upload format: a .jsonl file, one object per line:
    {"id": "A01", "response": "... ANSWER: B"}     (full response)
    {"id": "A01", "response": "B"}                  (bare answer)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gradio as gr
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from dataset import format_prompt, load_dataset  # noqa: E402
from scoring import score_all  # noqa: E402

ITEMS = load_dataset()

# Free Hugging Face Gradio Spaces run on ZeroGPU hardware, which refuses to start
# unless at least one @spaces.GPU function exists. This app needs no GPU, so the
# function below is never called. Locally the `spaces` package is not installed.
try:
    import spaces

    @spaces.GPU
    def _zerogpu_startup_check() -> None:
        """Satisfies the ZeroGPU startup check. Not used."""
        return None
except ImportError:
    pass


def score_upload(file) -> tuple[str, pd.DataFrame]:
    if file is None:
        return "Please upload a .jsonl file.", pd.DataFrame()
    path = file if isinstance(file, str) else file.name
    responses: dict[str, str] = {}
    try:
        for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                row = json.loads(line)
                responses[str(row["id"])] = str(row.get("response", ""))
    except (json.JSONDecodeError, KeyError) as exc:
        return f"Invalid file at line {n}: {exc}", pd.DataFrame()

    rows, s = score_all(ITEMS, responses)
    cats = "\n".join(f"| {c} | {a} % |" for c, a in s["by_category"].items())
    md = (
        f"## Overall accuracy: **{s['accuracy']} %**  ({s['n']} items)\n\n"
        f"Answers parsed: {s['parse_rate']} %  |  Responses received: {len(responses)}\n\n"
        f"| Category | Accuracy |\n|---|---|\n{cats}"
    )
    return md, pd.DataFrame(rows)


def show_item(item_id: str) -> str:
    it = next(i for i in ITEMS if i["id"] == item_id)
    return f"**{it['id']}** · {it['category']} · {it.get('difficulty')}\n\n```\n{format_prompt(it)}\n```"


with gr.Blocks(title="Digital Referee Benchmark") as demo:
    gr.Markdown(
        "# Digital Referee\n"
        "An LLM benchmark for football refereeing: rule application, match-state tracking "
        "and spatial offside reasoning."
    )
    with gr.Tab("Score responses"):
        upload = gr.File(label="Model responses (.jsonl)", file_types=[".jsonl"])
        btn = gr.Button("Score", variant="primary")
        result_md = gr.Markdown()
        result_df = gr.Dataframe(label="Per-item results")
        btn.click(score_upload, inputs=upload, outputs=[result_md, result_df])
    with gr.Tab("Browse questions"):
        picker = gr.Dropdown([i["id"] for i in ITEMS], value=ITEMS[0]["id"], label="Question")
        view = gr.Markdown(show_item(ITEMS[0]["id"]))
        picker.change(show_item, inputs=picker, outputs=view)

if __name__ == "__main__":
    demo.launch()
