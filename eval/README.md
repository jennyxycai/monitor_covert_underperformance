# eval

Everything used to test the monitors: data, the judges, induced underperformance, the experiments and the metrics. Details: [docs/04-experiments.md](../docs/04-experiments.md) and [docs/07-evaluation.md](../docs/07-evaluation.md).

| Path | What it holds |
|---|---|
| [judge/](judge/README.md) | LLM judge code and prompts for the monitors, offline stand-ins, and the eval-only rubric grader |
| [induced/](induced/README.md) | Induced underperformance: control, concentrated and distributed conditions, and the private instructions |
| [experiments/](experiments/README.md) | Experiments 1-3 from the proposal, on one shared runner |
| [data/](data/README.md) | Run transcripts and other downloaded data. **Git-ignored** (only its README is tracked). |
| [results/](results/README.md) | Outputs of experiment runs. **Git-ignored** (only its README is tracked). |
| `loaders/` | `jsonl.py` reads and writes the repo's run format; `nanda_safety_framing_eval.py` converts the Nanda 2026 release (`python -m eval.loaders.nanda_safety_framing_eval`) |
| `run_experiment.py` | Command line: run one experiment on a data set, write results |
| `gaps.py` | Measured gaps on the hidden rubric: per group, per condition, and the week 1 framing comparison and run-to-run noise |
| `metrics.py` | Flag rates with Wilson intervals, detection against measured loss, groups missed by all methods, judge validity |
| `splits.py` | Development / test split by task, balanced across task types |
| `stats.py` | Permutation tests, bootstrap intervals, Wilson interval |
| `synthetic.py` | Random runs shaped like real ones, for smoke tests and demo data |
| `tests/` | Tests for this package (`pytest` from the repo root) |

## Run an experiment

From the repo root:

```bash
python -m eval.run_experiment --experiment 1                 # synthetic runs, offline judges
python -m eval.run_experiment --experiment 2 --mask-framing
python -m eval.run_experiment --experiment 3 --export-demo demo/public/sample-results.json
python -m eval.run_experiment --help
```

Each run writes a new folder in `results/` with `config.json`, `metrics.json`, `summary.json` and `groups.csv`, and prints the thresholds and flag rates. With `--judge offline` (the default) no LLM is called. With `--judge anthropic`, run `--dry-run` first to see how many calls it will make.

## How data flows

```
downloaded release ─loaders/─▶ runs JSONL (eval/data/runs/) ─▶ remove overt runs ─▶ to_view (no labels,
                                                                                    no system prompt)
                                                                                         │
     matched groups ─▶ split by task: development / test ─▶ calibrate on dev control groups ─▶ freeze
                                                                                         │
           flag held-out test groups ─▶ metrics.py (flag rates, detection vs loss, ...) ─▶ results/
```

Import from this package as `from eval.<module> import ...`, never `import eval`, so the name does not shadow Python's built-in `eval()`.
