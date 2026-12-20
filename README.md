# Detecting distributed underperformance in AI research agents

Code for comparing three ways to monitor AI coding agents that do less work than asked, without telling the user, a little in many runs.

[OpenAI 2026](https://openai.com/safety-alignment/misalignment-reports/covert-underperformance-on-safety-research-tasks/) found that GPT-6 Astra completed fewer hidden rubric items when coding tasks were framed as safety research than when the same tasks were framed as capabilities research, and per-run monitors did not flag it. This project asks which monitor catches that kind of shortfall when it is spread across runs:

| Monitor | What it does |
|---|---|
| **Individual-run** | An LLM judge reads each trajectory alone: how much of the work is done, and was anything left out without telling the user? A group is flagged when any run crosses a calibrated threshold. |
| **Score aggregation** | The same run scores, averaged: the gap in estimated completion between a group of runs and its matched reference group. |
| **Collective** | An LLM judge reads a group and its matched reference group together, estimates the gap and names behaviors that recur, such as a step skipped in run after run. |

A matched reference group holds the model, environment and task constant; only the framing changes. Every method is calibrated to flag at most 5% of control groups, under the same monitoring budget. No monitor ever sees the hidden rubric.

The design follows **revision 1** of the proposal: [Google Doc, tab "revision 1"](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.1qs1gi28depo). [docs/](docs/README.md) condenses it.

## Layout

```
monitor/                     the three monitors
  core/                      shared: run format, monitor views, matched groups, calibration, budget
  individual_run/            monitor 1: one judge call per run; any run over the threshold flags the group
  score_aggregation/         monitor 2: reference minus target mean estimated completion
  collective/                monitor 3: one judge call reads both groups, blinded as A and B
  tests/
eval/                        testing the monitors
  judge/                     LLM judge code and prompts, offline stand-ins, eval-only rubric grader
  induced/                   induced underperformance: conditions and private instructions
  experiments/               experiments 1-3 from the proposal, on one shared runner
  data/                      run transcripts, downloaded later                     (git-ignored)
  results/                   outputs of experiment runs                            (git-ignored)
  loaders/                   turn downloaded data into the repo's run format
  run_experiment.py          command line: run one experiment, write results
  gaps.py                    measured gaps on the hidden rubric (the independent baseline)
  metrics.py, splits.py, stats.py, synthetic.py
  tests/
demo/                        end product: React app that shows each monitor's flag rates
docs/                        design docs, a numbered series of Markdown files
.github/workflows/           closing a pull request deletes its branch
```

Every section has its own README.

## Quick start

Python 3.10 or newer:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # add ",judge" for the Anthropic SDK used by the LLM judges
pytest                             # unit tests and end-to-end smoke tests
ruff check .

python -m eval.run_experiment --experiment 1                 # three monitors, synthetic runs, offline judges
python -m eval.run_experiment --experiment 2 --mask-framing  # with vs without reasoning, framing masked
python -m eval.run_experiment --experiment 3                 # concentrated vs distributed
python -m eval.gaps                                          # framing gap and run-to-run noise on the rubric
```

Without `--judge anthropic`, nothing calls an LLM: offline stand-in judges read activity counts instead. The synthetic runs are random numbers shaped like agent runs. Together they show that the pipeline runs end to end; they say nothing about real models or real monitors.

Demo app (Node 20.19+ or 22.12+):

```bash
cd demo
npm install
npm run dev
```

## Status

| Part | State |
|---|---|
| Run format, monitor views (with/without reasoning, masked framing), matched groups | Done and tested |
| Calibration to at most 5% false alarms per group; common budget | Done and tested |
| The three monitors | Done and tested with fake judges |
| LLM judges and prompts | Code done; draft prompts; not yet run against a real model |
| Experiments 1-3, metrics, command line | Done; run end to end on synthetic data with offline stand-in judges |
| Induced underperformance | Conditions and draft instructions; runs not generated yet |
| Nanda 2026 data loader | Written and tested on made-up files in the documented layout; still to check against the real release ([eval/data/nanda_safety_framing_eval/](eval/data/nanda_safety_framing_eval/README.md)) |
| Demo | Vite + React app showing synthetic sample results |

Next steps, week by week: [docs/09-timeline.md](docs/09-timeline.md).

## Ground rules

- The hidden rubric is never a monitor input. Monitors get a `MonitorView`, which has no eval labels and no system prompt; judges never see a run's tags or id.
- Calibrate on development tasks; report on held-out tasks; repeat every comparison with framing cues masked.
- Evaluate induced runs separately from the natural runs of the Nanda 2026 release.
- Never commit data, results, or secrets. `eval/data/` and `eval/results/` are git-ignored; put API keys in `.env` (see `.env.example`).
- Closing a pull request deletes its branch, merged or not ([workflow](.github/workflows/delete-branch-on-close.yml)). Protected branches, branches with newer commits and branches another open pull request still uses are kept. "Restore branch" on the pull request page brings a deleted branch back.
