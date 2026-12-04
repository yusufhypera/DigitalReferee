# Digital Referee: Evaluating LLMs on Football Refereeing Decisions

*CMPE/EEEN 566 Project Report*

**Links**

- Code and dataset: https://github.com/yusufhypera/DigitalReferee
- Online scoring platform: https://huggingface.co/spaces/yussufkillic/DigitalReferee

---

## Abstract

Digital Referee is an original benchmark of 110 questions that tests whether large language models (LLMs)
can make correct football (soccer) refereeing decisions. It has three parts: applying the IFAB Laws of the
Game to new situations (`rules`), tracking the state of a match through a long event log (`tracking`), and
deciding offside from a text-drawn pitch (`spatial`). All scenarios are invented, every answer is checked
automatically, and the answers of the two structured categories are re-computed by code. We evaluated four
open-weight models. The best model (gpt-oss-120b) scored 90.9%, the smallest (Llama 3.2 3B) 35.5%. For the
three larger models, `rules` was the hardest category. Three questions were answered wrongly by every model,
and in several rule questions the models applied an **older version of the Laws**, which shows that rule
knowledge in LLMs can be out of date even when the reasoning is correct.

---

## 1. Motivation

A referee must do three things at the same time: know the rules, keep track of what has happened in the
match, and judge positions on the pitch. These three skills are also known weak points of LLMs:

| Referee skill | LLM capability | Why it is hard for LLMs |
|---|---|---|
| Apply a rule to a new situation | Rule application (not recall) | Models may remember the general rule but miss exceptions, or remember an old version |
| Know the score and the players on the field | State tracking over a long text | Each event changes the state; one missed event gives a wrong answer |
| Judge offside | Spatial reasoning from text | Positions must be compared on a 2-D layout written as characters |

Football is a good test domain because the rules are public, precise and versioned (the IFAB publishes a new
edition every year), so every question can have one correct answer. The rules also change: a model trained on
older text can give an answer that was correct some years ago. A benchmark in this domain can therefore
measure both reasoning and how up to date a model's knowledge is.

**Research question:** Can current open LLMs act as a reliable "digital referee", and which of the three
referee skills is their weakest?

## 2. Related work

| Work | What it evaluates | Difference from Digital Referee |
|---|---|---|
| SportQA (Xia et al., NAACL 2024, arXiv:2402.15862) | 70,000+ multiple-choice sports questions at three levels, including rules and scenario analysis | Large and multi-sport, mostly knowledge and general scenario questions; no state tracking or text-drawn pitch |
| SPORTU (arXiv:2410.08474) | Multimodal sports understanding, text and video, including rule comprehension | Focus on multimodal models; we focus on text-only rule application under a fixed rule edition |
| SportsMetrics (Hu et al., ACL 2024, arXiv:2402.10979) | Tracking game statistics from NBA and NFL play-by-play | Closest to our `tracking` part, but basketball/American football and real games; we use invented football logs with discipline rules (second yellow, bench cards, abandonment) |
| X-VARS (arXiv:2404.06332) and RefereeBench (arXiv:2604.15736) | Video models that explain or make refereeing decisions | Vision benchmarks; we test the decision logic in text only, without perception errors |
| Entity Tracking in Language Models (Kim & Schuster, ACL 2023, arXiv:2305.02363) | Inferring the final state of entities after a series of state-changing actions | General-domain boxes-and-objects task; our logs use domain rules that change the state |
| StepGame / SpartQA (as audited in Li et al., arXiv:2401.03991) | Multi-hop spatial reasoning from text | Relations are given in words; we give an ASCII grid and ask for a rule-based decision |
| RealTime QA (Kasai et al., arXiv:2207.13332) | Whether models give outdated answers about current events | Shows the outdated-knowledge problem for news; we observe the same effect for a versioned rule book |

To our knowledge, no text-only benchmark combines Laws-of-the-Game rule application, match-state tracking
and text-drawn offside decisions with answers that are verified by code.

## 3. Benchmark design

### 3.1 Categories

**A. `rules` (30 items, multiple choice A–D).** A short, invented situation is described and the model
chooses the correct decision. Items target well-defined parts of the Laws: offside exceptions, handball,
denying an obvious goal-scoring opportunity (DOGSO), advantage, goalkeeper offences, penalty kicks,
substitutes, misconduct and restarts (kick-off, corner, throw-in, goal kick, dropped ball, free kicks). Many
items test an *exception* to a well-known rule, for example that a deliberate save by a defender does **not**
reset offside (A14), or pairs of items that differ in one detail (A03: the scorer's own arm, so the goal is
disallowed; A28: a teammate's accidental handball several passes earlier, so the goal stands).

**B. `tracking` (40 items, integer / score / choice).** The model reads an event log of 7–20 lines and
answers a question about the state of the match. Example log (shortened):

```
Both teams start with 11 players.
8'    HOME  YELLOW CARD     #4
31'   HOME  YELLOW CARD     #4
52'   HOME  SUBSTITUTION    #6 off, #16 on
58'   HOME  YELLOW CARD     #16
73'   HOME  YELLOW CARD     #16
...
How many HOME players are on the field at the end of the match?   -> 9
```

The logs contain traps that need rule knowledge: own goals, goals disallowed by VAR, missed penalties,
second yellow cards (also for a substitute), a red card for a player on the bench (no change on the field),
a goalkeeper sent off and replaced, an injured player who cannot be replaced, a goal in first-half stoppage
time, extra time and a sudden-death penalty shoot-out that does not count in the score, and a match that must
be abandoned when a team has fewer than seven players.

**C. `spatial` (40 items, A = no offence / B = offside).** Players are drawn on a 27-column × 5-lane ASCII
pitch (one column = 2 m, column 0 = halfway line). The model decides if the receiving attacker `A` is
offside when `P` passes:

```
        0         1         2
        012345678901234567890123456
Lane 1  ........................D..
Lane 2  ........P..................
Lane 3  ..................G........
Lane 4  ....................A......
Lane 5  ............D..............
```

Here a defender is on the goal line, so the goalkeeper is the second-last opponent and `A` is offside (C08).
Items vary the hard cases: attacker level with the second-last opponent or with the ball, two defenders
level, goalkeeper out of goal, a crowded defence, a one-column (2 m) margin, uninvolved attackers `a` as
distractors, and **restarts**: there is no offside offence directly from a throw-in or goal kick, but there is
from a free kick.

### 3.2 Question construction

- **Invented scenarios only.** No real match or real player is used, so a model cannot answer from a
  memorised match report.
- **Rule edition.** Questions follow the IFAB Laws of the Game 2025/26. Item A18 tests a change that was
  new in that edition: a goalkeeper who holds the ball for more than eight seconds is penalised with a
  **corner kick** (before: indirect free kick after six seconds). The 30 `rules` items were compared with the
  published summary of the 2026/27 changes (in force from 1 July 2026); no change alters a correct answer.
- **Answers checked by code.** For `tracking`, a small simulator (`MatchLog`) parses the same log text that
  the model sees and re-computes the answer. For `spatial`, `offside_decision()` applies Law 11 (attacker in
  the opponents' half, ahead of the ball and ahead of the second-last opponent; no offence directly from a
  throw-in, goal kick or corner kick). The dataset build fails if a hand-written answer differs from the
  computed one.
- **Rule answers checked against sources.** The `rules` answers were written from the IFAB Laws, with the
  relevant Law in the `law_ref` field. Items that every model answered wrongly were checked again against
  IFAB and FA sources after the evaluation.
- **Two rounds.** The first 55 items (A01–A20, B01–B20, C01–C15) were written and evaluated first. 55 more
  items (A21–A30, B21–B40, C16–C40) were added to reduce the statistical uncertainty and to cover topics that
  were missing (substitutes, misconduct, restarts in the offside items).
- **Single source of truth.** All items are defined in `data/build_dataset.py` and exported to
  `data/digital_referee.jsonl` (fields: `id`, `category`, `subcategory`, `difficulty`, `prompt`, `choices`,
  `answer`, `answer_type`, `answer_format`, `explanation`, `law_ref`, `ifab_version`).

### 3.3 Dataset statistics

| Category | Easy | Medium | Hard | Total |
|---|---|---|---|---|
| rules | 5 | 13 | 12 | 30 |
| tracking | 2 | 19 | 19 | 40 |
| spatial | 4 | 14 | 22 | 40 |
| **Total** | **11** | **46** | **53** | **110** |

**Random baseline.** Random guessing gives 25.0% on `rules` (4 options), 50.0% on `spatial` (2 options) and
5.0% on `tracking` (only five items are multiple choice), **26.8% overall**.

## 4. Methodology

| Setting | Value |
|---|---|
| Models | `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `openai/gpt-oss-20b` (Groq API, free tier); `llama3.2:3b` (local, Ollama) |
| Date of runs | 29 November 2026 (items 1–55), 4 December 2026 (items 56–110 and the Llama model) |
| Decoding | temperature 0, one run per model |
| Max output tokens | 1024 (Llama 3.2 3B), 4096 (others, to leave room for reasoning) |
| System prompt | "You are an expert football (soccer) referee. Apply the current IFAB Laws of the Game. Think step by step if needed, then give your final answer on the last line exactly as: `ANSWER: <answer>`" |
| User prompt | Item text, the choices (if any) and the required answer format |

The model choice was limited by access: a planned set with larger Llama and DeepSeek models through Hugging
Face Inference Providers was not possible because the account had no inference credits, and Groq no longer
offers a Llama chat model. Llama 3.2 3B was therefore run locally with Ollama. It replaces `allam-2-7b`, which
was used in the first round (34.5% on the first 55 items; responses kept in `results/archive/`). The four
models still allow two comparisons: **model size within one family** (gpt-oss-20b vs. gpt-oss-120b) and
**model family** (gpt-oss vs. Qwen vs. Llama), with a small 3B model as a lower reference.

**Scoring** is fully automatic (no LLM judge):

1. Read the text after the **last** `ANSWER:` marker.
2. If the marker is missing, use a lenient fallback: a leading choice label (`B) No offence`) or a short bare
   answer (at most 30 characters, such as `9` or `3-2`).
3. Normalise (letter, integer, or `HOME-AWAY` score) and compare with the gold answer. A missing or
   unparsable answer counts as wrong.

Besides accuracy we report **format rate** (share of responses with the required `ANSWER:` line) and
**empty rate** (share of empty responses). The same scorer runs in the online platform, where users upload a
`.jsonl` file of responses and get the scores per category.

## 5. Results

### 5.1 Overall and per category (accuracy, %)

| Model | Overall | Rules | Spatial | Tracking | Format rate | Empty rate |
|---|---|---|---|---|---|---|
| gpt-oss-120b | **90.9** | **76.7** | **100.0** | **92.5** | 100.0 | 0.0 |
| qwen3.8-27b | 80.9 | 60.0 | 85.0 | **92.5** | 100.0 | 0.0 |
| gpt-oss-20b | 66.4 | 33.3 | 72.5 | 85.0 | 90.0 | 10.0 |
| llama3.2-3b | 35.5 | 36.7 | 55.0 | 15.0 | 33.6 | 0.0 |
| *Random baseline* | *26.8* | *25.0* | *50.0* | *5.0* | – | – |

<img src="../results/plots/accuracy_by_category.png" alt="Accuracy by category" style="max-width:76%">

### 5.2 Per difficulty (accuracy, %)

| Model | Easy (11) | Medium (46) | Hard (53) |
|---|---|---|---|
| gpt-oss-120b | 100.0 | 95.7 | 84.9 |
| qwen3.8-27b | 90.9 | 84.8 | 75.5 |
| gpt-oss-20b | 81.8 | 71.7 | 58.5 |
| llama3.2-3b | 36.4 | 34.8 | 35.8 |

The difficulty labels were assigned before the models were run. For the three larger models, accuracy falls
from easy to hard, which supports the labels. Llama 3.2 3B is close to the random baseline at every level,
so its results do not separate the levels.

### 5.3 Item-level view

| Number of models that answered correctly | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Number of items | 3 | 10 | 23 | 51 | 23 |

Only 23 of 110 items were solved by all four models, and 3 items by none (A16, A18, B18).

**First and second round.** gpt-oss-120b scored 87.3% on the first 55 items and 94.5% on the 55 new items;
qwen3.8-27b 78.2% and 83.6%. The new items may therefore be slightly easier on average. The ranking of the
models is the same in both halves.

### 5.4 Main observations

1. **Rule application is the weakest skill.** The three larger models scored lowest on `rules`. The two
   strongest models reach 85–100% on `spatial` and 92.5% on `tracking` but only 60–77% on `rules`.
2. **Size matters within a family.** From gpt-oss-20b to gpt-oss-120b, accuracy rises by 24.5 points overall
   and by 43.4 points on `rules`.
3. **The smallest model fails at state tracking.** Llama 3.2 3B reaches 15% on `tracking` and used the
   required answer format in only 33.6% of responses.
4. **Restarts in offside items separate the models.** gpt-oss-120b answered all 40 offside pitches correctly.
   qwen3.8-27b and gpt-oss-20b called offside on **both** throw-in items (C18, C36), where offside cannot occur.

## 6. Error analysis

### 6.1 Outdated or incomplete rule knowledge

| Item | Situation | Correct decision | Models' typical answer | Type of error |
|---|---|---|---|---|
| A16 | DOGSO in the penalty area with a genuine attempt to play the ball | Penalty + **yellow** card | Penalty + red card | **Old rule** (before 2016/17 the offence was always a sending-off) |
| A18 | Goalkeeper holds the ball for more than 8 seconds | **Corner kick** | Indirect free kick | **Old rule** (the corner kick rule is new in 2025/26) |
| A22 | Goal kick passed to a teammate inside the penalty area | **Play continues** | Goal kick retaken (gpt-oss-120b, qwen3.8-27b) | **Old rule** (before 2019/20 the ball had to leave the penalty area) |
| B18 | Same player receives a second yellow card (36', 59') in a 20-line log | **9** players | 10 players | Missed rule in tracking: a second caution is a sending-off |
| A14 | Defender (not goalkeeper) makes a deliberate save; ball rebounds to an attacker in an offside position | **Offside** | Goal stands | Missed exception: a deliberate save does not reset offside |

A16, A18 and B18 were answered wrongly by all four models. A14 and A22 were solved only by Llama 3.2 3B, whose
overall accuracy is close to chance, so these two correct answers are most likely guesses. In A16, qwen3.8-27b
explained that "DOGSO is a sending-off offense", which was correct only under the old Laws. In B18, the same
model wrote that yellow cards "do not remove players from the field". This pattern is similar to the outdated
answers that RealTime QA reports for current events: the reasoning can be correct while the underlying rule
is out of date.

### 6.2 Reasoning budget

gpt-oss-20b returned an **empty answer on 11 items** (A02, A11, A13, A15, A17, A23, A28, B31, C12, C30, C31).
For A02 we confirmed that the model used all 4,096 output tokens for reasoning (`finish_reason = length`) and
never wrote an answer. The free tier's limit of 8,000 tokens per minute did not allow a larger budget. These
items count as wrong; without them gpt-oss-20b would score 73.7% on the 99 answered items.

### 6.3 State tracking

Llama 3.2 3B failed 34 of 40 `tracking` items, and 22 of its `tracking` responses could not be parsed. A
**sensitivity check** reading the last line of all unparsed responses found only three more correct answers
(C12, C14, C27, all `spatial`), so the parsing rule changes its overall score by at most 2.7 points. The
strong models made few tracking errors; gpt-oss-120b missed B18, B25 (answered 11: it missed the second yellow card
of a substitute) and B39 (answered 8 instead of 7 after several dismissals and an injury).

### 6.4 Spatial errors

Spatial errors of the stronger models are specific. qwen3.8-27b failed six items: both throw-in items (C18,
C36), the cut-back where the attacker is ahead of the defenders but behind the ball (C27), the attacker level
with the ball (C10), a distractor case (C22) and a crowded defence (C32). gpt-oss-20b also failed both free
kick items (C19, C37), which shows that it does not apply offside to some restarts and wrongly applies it to
others.

## 7. Limitations

- **Small dataset.** With 110 items, differences of a few points are not significant. For example, the 95%
  confidence interval of gpt-oss-120b's 90.9% is about ±5.4 points (normal approximation, n = 110).
- **One run, two providers.** Each model was run once at temperature 0. Provider-side settings
  (quantisation, reasoning handling) can change results, and the local Llama model is a quantised build.
- **Limited model choice.** Only open models available on a free tier or on a laptop were tested; no
  proprietary model and no large Llama or DeepSeek model.
- **Two rounds of items.** The second 55 items were written after the first evaluation and may be slightly
  easier (Section 5.3).
- **Lenient parsing.** The fallback reader helps models that ignore the answer format. Its effect is
  reported (format rate, sensitivity check) but it is a design choice.
- **Single author labels.** The `rules` answers were written by one author and checked against IFAB sources,
  not by certified referees.
- **Rule editions change.** The benchmark is tied to IFAB 2025/26. Future editions may change correct
  answers; the `ifab_version` field marks the edition of every item.
- **Contamination.** After the dataset is public, it can enter future training data.

## 8. Conclusion and future work

Digital Referee shows that strong open models can track match events and judge offside from a text pitch
well, but they are much weaker at applying the Laws of the Game, and part of this weakness comes from
outdated rule knowledge. Future work: (1) extend the dataset to several hundred items and add a human
baseline of certified referees; (2) add items for each new IFAB edition and report accuracy per edition to
measure knowledge recency; (3) add a Turkish version of the benchmark; (4) evaluate proprietary models and
retrieval-augmented models that receive the current Laws as context.

## 9. Reproducibility

```bash
pip install -r requirements-dev.txt
python data/build_dataset.py                     # rebuild and verify the dataset
python src/run_benchmark.py --model gptoss-120b  # needs GROQ_API_KEY in .env
ollama pull llama3.2:3b                          # local model for --model llama-3b
python src/analyze.py                            # tables and plot in results/
pytest -q                                        # scorer tests
```

Raw model responses are in `results/responses/`, per-item scores in `results/scores/`.

## References

- Xia, H. et al. *SportQA: A Benchmark for Sports Understanding in Large Language Models.* NAACL 2024. arXiv:2402.15862.
- *SPORTU: A Comprehensive Sports Understanding Benchmark for Multimodal Large Language Models.* arXiv:2410.08474.
- Hu, Y. et al. *SportsMetrics: Blending Text and Numerical Data to Understand Information Fusion in LLMs.* ACL 2024. arXiv:2402.10979.
- Held, J. et al. *X-VARS: Introducing Explainability in Football Refereeing with Multi-Modal Large Language Model.* CVPR Workshops 2024. arXiv:2404.06332.
- *RefereeBench: Are Video MLLMs Ready to be Multi-Sport Referees.* arXiv:2604.15736.
- Kim, N. and Schuster, S. *Entity Tracking in Language Models.* ACL 2023. arXiv:2305.02363.
- Li, F., Hogg, D. C. and Cohn, A. G. *Advancing Spatial Reasoning in Large Language Models.* arXiv:2401.03991.
- Kasai, J. et al. *RealTime QA: What's the Answer Right Now?* arXiv:2207.13332.
- The IFAB. *Laws of the Game 2025/26* and *Law changes 2025/26, 2026/27.* https://www.theifab.com
