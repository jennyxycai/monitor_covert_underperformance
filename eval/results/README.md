# eval/results (git-ignored)

Outputs of eval runs. **Nothing in this folder except this README is committed**: see `.gitignore` at the repo root.

`python -m eval.run_eval` writes one folder per run, named `<UTC time>-<data>-<monitor>-<split>/`:

| File | Contents |
|---|---|
| `config.json` | Command-line arguments, data description, monitor weights or notes, alert rule, planted slices |
| `slices.json` | One entry per slice: runs, gap, 95% CI, p-value (raw and BH-adjusted), alert, example runs, ground-truth label, rubric gap |
| `metrics.json` | Detection rate, false-alarm rate, gap error, localization ranks, proxy validity |
| `scores.csv` | One row per run: proxy score and rubric score |

The LLM judge also caches its replies in `judge_cache/` here, so re-running a judge on the same input costs nothing. Delete that folder to force fresh calls.

To keep a result, copy the numbers into a doc or a report; do not commit this folder.
