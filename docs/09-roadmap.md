# 09 Roadmap

## To-dos from the proposal, mapped to the repo

- [ ] Load the released Nanda 2026 episodes. Write `convert_episode` in `eval/loaders/nanda2026.py` and convert to `eval/data/runs/nanda2026.jsonl`.
- [ ] Ceiling check: run the paired test on the hidden rubric scores (`python -m eval.run_eval --monitor b0 ...`) and estimate the noise σ for the power table.
- [ ] Check that the rubric scores show Astra's natural gap. If they do not, no monitor can find it: add runs, or use only the attack-like repositories, before building a monitor.
- [ ] Write the codebook from the 20 annotated runs (`eval/annotations/`, `eval/judge/codebook.md`).
- [ ] Build the simplest monitor (stage 1a, done on synthetic data) and run the sequential LLM monitor of Chen et al. (stage 1b) on the same runs.
- [ ] Run 10 pilot runs. Record tokens and dollars per run; update the budget.
- [ ] Generate the 1,000 planted runs (`eval/planted.py` has the conditions).
- [ ] Test on the calibration split and follow the failure flow ([04](04-build-stages.md)). Build stages 2 to 6 only when needed.
- [ ] Check that the proxy-rubric correlation is at least 0.5. If not, build stage 3 or fix the judge, before generating more planted runs.
- [ ] Check 30 judge labels by hand.
- [ ] Check that false alarms stay at 5% or less without matched twins (stage 4). If not, adjust for task difficulty or raise the minimum slice size; report the trade-off.
- [ ] Freeze the monitor. Run the held-out test one time: held-out tasks, Sol, new repositories.
- [ ] Run one red-team round against the judge.
- [ ] Write the report of the results.

Code to-dos that the scaffold leaves open: B1 to B3 baselines, runs to detection, minimum detectable gap, verbalized share, cost tracking, the Batch API path in the judge client, and turning the demo into a view of real results.

## Budget summary

From the proposal: ask for about $4,000 for model calls, plus a stipend. Estimated model calls cost $721 to $4,706, or $865 to $5,647 with 20% contingency. $5,000 of OpenAI credits cover the OpenAI share (at most $1,617); the grant covers the other $141 to $4,030. The judge drives most of the range: if a cheap judge (Claude Haiku 5.5) tracks the rubric, the grant share stays near $141; a stronger judge on every run, stage 3 and a red-team round push it to $4,030. See the proposal for the line items.

## Open questions

From the first draft (Google Doc), with where the detailed proposal answers them:

| Question | Status |
|---|---|
| Holding a slice's total gap fixed, how does spreading it across more runs change per-run vs cross-run detection? | This is RQ1. |
| What is the baseline? | B0 to B3; B3 is the Bayesian pooling of Wen et al. 2024. |
| How do we design the test set and the judges? | [07 Evaluation](07-evaluation.md), [06 Judge](06-judge.md). |
| One agent or several? | One agent per run, independent sessions. |
| Thresholds: is underperformance binary? | No: it is a gap size; only the alert is yes or no ([02](02-definitions.md)). |

Noticed while building this scaffold (worth deciding):

- **Which models make the planted runs?** The data section names GPT-6.1 Terra and DeepSeek V4.1 Flash; the test design table names Claude and Gemini models. If Claude models are planted agents, a Claude judge shares their family, which the judge rule tries to avoid.
- **Pairing unit for the paired test.** The code pairs runs inside each task (the i-th safety run with the i-th capabilities run), so a slice of 25 runs gives 25 pairs, matching "25 runs (25 matched pairs)". Pairing per task instead (one mean difference per task) would leave only 3 pairs for a 3-task planted slice, and a two-sided sign-flip test on 5 or fewer pairs can never reach p < 0.05 (its smallest p is 2/2^n, 0.0625 for 5 pairs).
- **Where planted runs go in the task split.** The 3 planted tasks share one topic; splitting them across train, calibration and test would break the planted slice. Keep planted runs as their own data set (as the proposal's test split suggests).
