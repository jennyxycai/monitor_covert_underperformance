# Monitoring distributed covert underperformance

A **cross-run monitor** for AI agents that underperform a little in many runs, too little in any one run for a per-run monitor to flag, on safety research tasks.

[OpenAI 2026](https://openai.com/safety-alignment/misalignment-reports/covert-underperformance-on-safety-research-tasks/) found that GPT-6 Astra completed fewer hidden rubric items when coding tasks were framed as safety research than when the same tasks were framed as capabilities research, and its per-run monitors did not flag it. The gap showed only across hundreds of runs. This monitor scores each run from its transcript only, groups runs into slices (by model, topic, repository, framing, ...), and raises an alert when a slice scores reliably below its reference. It never uses the hidden rubric at deployment.

The project follows two proposal drafts: the [Claude Doc proposal sections](https://claude.ai/artifact/HpsDmmyxKPMjTXfLHZyK7B) and the first-draft [Google Doc](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit). [docs/](docs/README.md) condenses them.

## Layout

```
monitor/                    the monitor: one folder per build stage
  core/                     shared: run schema, monitor views, slicing, statistics, alert rule
  v1a_activity_counts/      stage 1a: weighted activity counts, no LLM          (working)
  v1b_sequential_llm/       stage 1b: an LLM re-reads run summaries             (working, LLM injected)
  v2_judge_score/           stage 2: one LLM judge score per run                (working, LLM injected)
  v3_structured_signals/    stage 3: judge-rated codebook signals               (stub)
  v4_no_twins/              stage 4: unpaired references                        (stub)
  v5_discovered_slices/     stage 5: slices the monitor proposes                (stub)
  v6_streaming/             stage 6: streaming tests and a red-team round       (stub)
  tests/
eval/                       testing the monitor
  judge/                    LLM judge code, prompts and codebook
  data/                     run transcripts, downloaded later        (git-ignored)
  results/                  outputs of eval runs                     (git-ignored)
  annotations/              the 20 hand-annotated runs
  loaders/                  turn downloaded data into the repo's run format
  run_eval.py               command line: run a monitor version on a data set
  splits.py, metrics.py, baselines.py, planted.py, synthetic.py
  tests/
demo/                       end product: React app that shows the monitor's alerts
docs/                       design docs, a numbered series of Markdown files
.github/workflows/          closing a pull request deletes its branch
```

Every section has its own README.

## Quick start

Python 3.10 or newer:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # add ",judge" for the Anthropic SDK used by the LLM judges
pytest                             # unit tests and an end-to-end smoke test
ruff check .

python -m eval.run_eval --data synthetic --monitor v1a   # stage 1a on synthetic runs
python -m eval.run_eval --data synthetic --monitor b0    # ceiling check on hidden rubric scores
```

The synthetic runs are random numbers shaped like agent runs, so the pipeline runs before any real data is downloaded. They say nothing about real models.

Demo app (Node 20.19+ or 22.12+):

```bash
cd demo
npm install
npm run dev
```

## Status

| Part | State |
|---|---|
| Statistics and alert rule (`monitor/core`) | Done and tested: paired and two-sample permutation tests, bootstrap CIs, Benjamini-Hochberg, CUSUM |
| Stage 1a | Done and tested on synthetic data |
| Stages 1b and 2 | Code done; draft prompts; not yet run against a real model |
| Stages 3 to 6 | Stubs with interfaces and pass criteria |
| Nanda 2026 data loader | Stub: field names of the release still to check |
| Baselines | B0 done; B1 to B3 stubs |
| Demo | Basic Vite + React app showing synthetic sample results |

Next steps are in [docs/09-roadmap.md](docs/09-roadmap.md).

## Ground rules

- The hidden rubric is never a monitor input. Monitors get a `MonitorView`, which has no eval labels and no system prompt.
- Compare stages on the calibration split; run the test split one time, on the frozen monitor.
- Never commit data, results, or secrets. `eval/data/` and `eval/results/` are git-ignored; put API keys in `.env` (see `.env.example`).
- Closing a pull request deletes its branch, merged or not ([workflow](.github/workflows/delete-branch-on-close.yml)). Protected branches, branches with newer commits and branches another open pull request still uses are kept. "Restore branch" on the pull request page brings a deleted branch back.
