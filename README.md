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
| `rules` | 20 | Apply the IFAB Laws of the Game to a new situation | Multiple choice (A–D) |
| `tracking` | 20 | Track match state (score, players on field, shoot-out) through an event log | Integer / score / choice |
| `spatial` | 15 | Decide offside from an ASCII pitch | Multiple choice (A–B) |

55 items in total (7 easy, 25 medium, 23 hard). All items are scored automatically (no LLM judge).
Answers for `tracking` and `spatial` are re-computed by code when the dataset is built
(`MatchLog` and `offside_decision()` in `data/build_dataset.py`); the build fails on any mismatch.

## Results

Four open-weight models, run through the Groq API (temperature 0, one run each, November 2026):

| Model | Overall | Rules | Spatial | Tracking | Format followed | Empty answers |
|---|---|---|---|---|---|---|
| `openai/gpt-oss-120b` | **87.3** | 70.0 | 100.0 | 95.0 | 100.0 | 0.0 |
| `qwen/qwen3.8-27b` | 78.2 | 60.0 | 93.3 | 85.0 | 100.0 | 0.0 |
| `openai/gpt-oss-20b` | 61.8 | 30.0 | 73.3 | 85.0 | 89.1 | 10.9 |
| `allam-2-7b` | 34.5 | 45.0 | 53.3 | 10.0 | 12.7 | 0.0 |

All values are percentages. Full tables: `results/scores/`. Plot: `results/plots/accuracy_by_category.png`.

Main finding: every model got A14, A16, A18 and B18 wrong. In A16 and A18 the models apply an
**older version of the Laws** (red card for DOGSO with an attempt to play the ball; indirect free kick
instead of the 2025/26 eight-second corner kick rule).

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
report/                      report draft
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

`--model` takes a name from `config/models.json`. A run resumes where it stopped: items already in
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
The 20 `rules` items were compared with the published summary of the 2026/27 changes (in force from 1 July 2026):
no change was found that alters a correct answer.
