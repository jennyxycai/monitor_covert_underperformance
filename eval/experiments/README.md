# eval/experiments

The proposal's three experiments, on one shared runner. Details: [docs/04-experiments.md](../../docs/04-experiments.md).

| Key | Module | Proposal | Access conditions | Reports |
|---|---|---|---|---|
| 1 | `exp1_monitor_comparison.py` | 3.2 | with reasoning | Flag rate per method and condition; collective minus score aggregation and minus individual-run |
| 2 | `exp2_reasoning_access.py` | 3.3 | no reasoning, with reasoning | Gain from reasoning per method; collective without reasoning minus individual-run with it |
| 3 | `exp3_diffusion.py` | 3.4 | with reasoning | Distributed minus concentrated per method; collective minus individual-run in each; detection against measured loss |

Each module has a `CONFIG` (an `ExperimentConfig`) and a `summarize(result)` function.

| File | What it holds |
|---|---|
| `runner.py` | `run_experiment`: removes overt runs, builds views and matched groups, splits by task, calibrates each method on development control groups (shuffled-label controls on natural data), flags held-out groups, and collects metrics |
| `judges.py` | `offline_judges` (stand-ins, free) and `anthropic_judges(model)` (Claude, cached and metered, costs money) |

Run them with `python -m eval.run_experiment --experiment <key>` (see `--help`).
