---
title: Digital Referee
emoji: ⚽
colorFrom: green
colorTo: gray
sdk: gradio
sdk_version: 6.32.0
python_version: '3.12'
app_file: app/app.py
pinned: false
short_description: LLM benchmark for football refereeing decisions
---

# Digital Referee — an LLM benchmark for football refereeing

Digital Referee tests whether LLMs can **apply** football rules, not only recall them.
All questions use invented situations, so models cannot answer from memorised match reports.

| Category | Items | What it measures | Answer type |
|---|---|---|---|
| `rules` | 30 | Apply the IFAB Laws of the Game to a new situation | Multiple choice (A–D) |
| `tracking` | 40 | Track match state (score, players on field, shoot-out) through an event log | Integer / score / choice |
| `spatial` | 40 | Decide offside from an ASCII pitch, including restarts (throw-in, goal kick, free kick) | Multiple choice (A–B) |

110 items in total (11 easy, 46 medium, 53 hard). All items are scored automatically (no LLM judge).
Answers for `tracking` and `spatial` are re-computed by code when the dataset is built
(`MatchLog` and `offside_decision()` in `data/build_dataset.py`); the build fails on any mismatch.

## Results

Four open-weight models, temperature 0, one run each. Three run through the Groq API; Llama 3.2 3B runs
locally with Ollama (Groq no longer offers a Llama chat model). Runs: 29 November and 4 December 2026.

| Model | Overall | Rules | Spatial | Tracking | Format followed | Empty answers |
|---|---|---|---|---|---|---|
| `openai/gpt-oss-120b` | **90.9** | 76.7 | 100.0 | 92.5 | 100.0 | 0.0 |
| `qwen/qwen3.8-27b` | 80.9 | 60.0 | 85.0 | 92.5 | 100.0 | 0.0 |
| `openai/gpt-oss-20b` | 66.4 | 33.3 | 72.5 | 85.0 | 90.0 | 10.0 |
| `llama3.2:3b` (Ollama) | 35.5 | 36.7 | 55.0 | 15.0 | 33.6 | 0.0 |
| *Random baseline* | *26.8* | *25.0* | *50.0* | *5.0* | – | – |

All values are percentages. Full tables: `results/scores/`. Plot: `results/plots/accuracy_by_category.png`.
An earlier run of `allam-2-7b` on the first 55 items is kept in `results/archive/` (not in the tables).

Main finding: `rules` is the weakest category for the three larger models, and part of the errors come from an
**older version of the Laws**. Every model got A16, A18 and B18 wrong: red card for DOGSO with an attempt to play
the ball (old rule), indirect free kick instead of the 2025/26 eight-second corner kick rule, and a missed second
yellow card. In A22 the two strongest models also applied the pre-2019 goal kick rule.

## Project structure

```
data/build_dataset.py        question source (edit here, then rebuild)
data/digital_referee.jsonl   the dataset
config/models.json           models to test (Groq, HF Inference Providers, OpenAI, Anthropic, Gemini, Ollama)
src/run_benchmark.py         ask a model all questions -> results/responses/
src/analyze.py               score all models -> results/scores/, results/plots/
src/scoring.py               answer extraction and scoring
app/app.py                   Gradio app: upload responses, get a score
tests/                       pytest tests for the scorer
report/                      report (full and short), build_pdf.py
```

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                                  # add GROQ_API_KEY (free tier) or other keys
python data/build_dataset.py                          # rebuild the dataset
python src/run_benchmark.py --model gptoss-120b --limit 3
python src/analyze.py
python app/app.py                                     # local web app
pytest -q
```

`--model` takes a name from `config/models.json`. For `llama-3b`, install Ollama and run
`ollama pull llama3.2:3b` first (no API key needed). A run resumes where it stopped: items already in
`results/responses/<model>.jsonl` are skipped, so a run that hit a rate limit can simply be started again.

## Scoring

- The scorer reads the text after the **last** `ANSWER:` line.
- If that line is missing, a lenient fallback reads a leading choice label (`B) No offence`) or a short bare answer (`9`, `3-2`).
- `format_rate` reports how often the model used the required `ANSWER:` line; `empty_rate` reports empty
  responses (for example a reasoning model that used the whole token budget before answering).
- A missing or unparsable answer counts as wrong.

## Response file format (for the web app)

One JSON object per line:

```json
{"id": "A01", "response": "The throw-in exception applies... ANSWER: B"}
```

The scorer reads the text after the last `ANSWER:` marker. A bare answer (`"B"`, `"9"`, `"3-2"`) also works.

## Deployment (Hugging Face Space)

The YAML block at the top of this README configures the Space (Gradio SDK, entry point `app/app.py`).
The same repository is pushed to GitHub and to the Space:

```bash
git remote add origin https://github.com/<user>/DigitalReferee.git
git remote add space  https://huggingface.co/spaces/<user>/DigitalReferee
git push origin main
git push space main
```

The Space installs `requirements.txt` (runtime only). Use `requirements-dev.txt` locally.
Free Gradio Spaces run on ZeroGPU hardware, so `app/app.py` defines an unused `@spaces.GPU` function to pass the startup check.
PNG files are stored with Git LFS (required by Hugging Face for binary files).

## Rules version

Questions follow the **IFAB Laws of the Game 2025/26** (`IFAB_VERSION` in `data/build_dataset.py`).
All 30 `rules` items were compared with the published summary of the 2026/27 changes (in force from 1 July 2026):
no change was found that alters a correct answer.
