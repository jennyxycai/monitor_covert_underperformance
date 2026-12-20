# eval/results (git-ignored)

Outputs of experiment runs. **Nothing in this folder except this README is committed**: see `.gitignore` at the repo root.

`python -m eval.run_experiment` writes one folder per run, named `<UTC time>-exp<k>-<data>[-masked]/`:

| File | Contents |
|---|---|
| `config.json` | Command-line arguments, data description, judge, and the full experiment config (access conditions, methods, budget, false-alarm rate, seed) |
| `metrics.json` | Thresholds and calibration per method; share of held-out groups flagged per access condition, method and condition (with 95% Wilson intervals), also per task type; detection against measured loss; groups no method flags; realized rubric gaps; judge validity; judge usage |
| `summary.json` | The experiment's own comparison (for example, collective minus score aggregation per condition) |
| `groups.csv` | One row per (access condition, method, group): split, condition, statistic, threshold, flagged, measured rubric gap |

The LLM judges also cache their replies in `judge_cache/` here, so re-running a judge on the same input costs nothing. Delete that folder to force fresh calls.

To keep a result, copy the numbers into a doc or a report; do not commit this folder.
