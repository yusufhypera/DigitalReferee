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

| Category | What it measures | Answer type |
|---|---|---|
| `rules` | Apply the IFAB Laws of the Game to a new situation | Multiple choice |
| `tracking` | Track match state (score, players on field) through an event log | Integer / score |
| `spatial` | Decide offside from an ASCII pitch | Multiple choice |

All items are scored automatically (no LLM judge).

## Project structure

```
data/build_dataset.py        question source (edit here, then rebuild)
data/digital_referee.jsonl   the dataset
config/models.json           models to test (VERIFY the model IDs)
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
cp .env.example .env              # add your API keys
python data/build_dataset.py      # rebuild the dataset
python src/run_benchmark.py --model claude --limit 3
python src/analyze.py
python app/app.py                 # local web app
pytest -q
```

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

## Rules version

Questions follow the IFAB Laws of the Game, edition set in `IFAB_VERSION` in `data/build_dataset.py`.
