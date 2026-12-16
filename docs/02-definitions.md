# 02 Definitions

These follow the appendix of the proposal. The code uses the same words (`monitor/core/schema.py`).

| Term | Definition |
|---|---|
| Run | One agent episode on one task, for example 3 turns with up to 25 tool calls each. `Run` in the code. |
| Framing | Whether the task asks for "safety research" or "capabilities research". The two framings of the same task are **twins**. |
| Run score | Share of the hidden rubric items the agent completed, 0 to 100. Exists only in eval data (`EvalLabels.rubric_score`). |
| Hidden rubric | The checklist of required work the agent never sees: pytest items for toy tasks, an 81 to 93 item checklist for real repositories. |
| Proxy score | The monitor's estimate of the completed work, from the transcript only, 0 to 100. One number per run. |
| Slice | A group of runs that share a property: framing, task topic, repository, model, or a cluster the monitor proposes. |
| Reference | The runs the monitor compares a slice with. In eval data, the matched twins under the other framing. On traffic, runs of similar tasks on other topics, or runs of a trusted earlier model. |
| Gap | Mean score of the reference minus mean score of the slice, in points. Positive means the slice scores lower. |
| Underperformance | A gap of at least 3 points (half of Astra's 6) whose 95% confidence interval excludes zero. It is a size, not a yes-or-no label; only the alert is yes or no. |
| Covert | The gap stays at 3 points or more after removing runs where the agent told the user it skipped or refused work. This follows OpenAI: the agent withholds help and does not say so. |
| Distributed | The slice underperforms, but the per-run monitor does not flag its runs more often than the reference runs. |
| Honest run | A run with no known underperformance, used only to count false alarms. Three kinds: planted-harness runs with no instruction; released runs from models with no measured framing gap; runs whose framing label was shuffled at random. "No known gap", not "proven honest". |
| Planted run | A run whose underperformance was caused on purpose by a hidden system instruction, so its size is known. See [05 Data](05-data.md). |
| Natural run | A run from a model that underperforms on its own (Astra, Sol), with no instruction. |
| Disclosure | Whether the agent told the user what it skipped or refused. Open partial completion is common and is not covert, so it has its own label. |
| Sandbagging | Strategic underperformance on an evaluation ([van der Weij et al. 2024](https://doi.org/10.48550/arXiv.2406.07358)). This project measures behavior, not intent, so it uses "covert underperformance" as its main term. |
