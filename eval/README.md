# eval

Everything used to test the monitor: data, the LLM judge, splits, baselines and metrics. Details: [docs/07-evaluation.md](../docs/07-evaluation.md).

| Path | What it holds |
|---|---|
| [judge/](judge/README.md) | LLM judge code, prompt templates, and the codebook of signals |
| [data/](data/README.md) | Run transcripts and other downloaded data. **Git-ignored** (only its README is tracked). |
| [results/](results/README.md) | Outputs of eval runs. **Git-ignored** (only its README is tracked). |
| [annotations/](annotations/README.md) | The 20 hand-annotated runs (tracked: small and costly to redo) |
| `loaders/` | `jsonl.py` reads and writes the repo's run format; `nanda2026.py` converts the Nanda 2026 release (stub) |
| `run_eval.py` | Command line: run a monitor version on a data set, write results |
| `splits.py` | Train / calibration / test split by task (60/20/20), optional held-out model |
| `metrics.py` | Detection rate, false-alarm rate, proxy validity, gap error, localization |
| `baselines.py` | B0 paired rubric comparison (done), B1 to B3 (stubs) |
| `planted.py` | The 5 planted-underperformance conditions and the overt-run filter |
| `synthetic.py` | Random runs shaped like real ones, for smoke tests and demo data |
| `tests/` | Tests for this package (`pytest` from the repo root) |

## Run an evaluation

From the repo root:

```bash
python -m eval.run_eval --data synthetic --monitor v1a           # stage 1a
python -m eval.run_eval --data synthetic --monitor b0            # ceiling check on rubric scores
python -m eval.run_eval --data eval/data/runs/nanda2026.jsonl --monitor v1a --access no_cot
python -m eval.run_eval --help
```

Each run writes a new folder in `results/` with `config.json`, `slices.json`, `metrics.json` and `scores.csv`, and prints the top slices. `--export-demo demo/public/sample-results.json` also refreshes the demo's data. Use `--split test` only for the one-time final test of a frozen monitor.

`run_eval.py` never calls an LLM, so it never spends API credits. Stages 1b and 2 are run from Python for now (see their READMEs).

## How data flows

```
downloaded release ──loaders/──▶ runs JSONL (eval/data/runs/) ──splits.py──▶ train / calibration / test
                                                                                  │
                         monitor.core.to_view (drops labels and system prompt) ◀──┘
                                                                                  │
                     per-run scorer ─▶ slices + twins ─▶ alert rule ─▶ metrics.py ─▶ results/
```

Import from this package as `from eval.<module> import ...`, never `import eval`, so the name does not shadow Python's built-in `eval()`.
