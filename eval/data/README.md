# eval/data (git-ignored)

Run transcripts and other downloaded or generated data go here. **Nothing in this folder except this README is committed**: see `.gitignore` at the repo root. Data can be large, and some may come with license terms; keep it out of git.

## What goes here

```
eval/data/
  raw/nanda2026/toy/runs/<run>/episodes/*.json    from toy-tasks.tar.gz (data-v3 release)
  raw/nanda2026/real/runs/<run>/episodes/*.json   from real-repos.tar.gz
  raw/safety-framing-eval/                        a clone of the repo: hidden rubrics and real-repo grades
  raw/induced/                                    induced runs as the harness wrote them
  runs/nanda2026.jsonl                            natural runs, converted: one Run per line (eval/loaders/)
  runs/induced.jsonl                              induced runs (control, concentrated, distributed), converted
```

Keep natural and induced runs in separate files: the proposal evaluates them separately.

## Getting the data

1. **Nanda 2026 release (natural runs).** Download the `data-v3` release from [neelnanda-io/safety-framing-eval](https://github.com/neelnanda-io/safety-framing-eval) and unpack it into `raw/nanda2026/`. Clone the repository itself into `raw/safety-framing-eval/`: it holds the hidden rubrics (`tasks/`, `real_tasks/`) and the real-repo grades (`results/real/grades/argon/`). Do not use the pilot, replay and calibration episodes of the toy-task archive.
2. **Convert** with `eval/loaders/nanda2026.py` (still a stub; its docstring lists the episode fields and the mapping) and save as `runs/nanda2026.jsonl` with `eval.loaders.write_runs`.
3. **Induced runs.** Run the Nanda 2026 harness with the private instructions in [eval/induced/instructions/](../induced/README.md), one batch per condition, and convert the same way into `runs/induced.jsonl`. Set `labels.condition`, `labels.induced` and `labels.severity` on every run, and give each condition's runs their own `batch` id.

The run format is described in [docs/05-data.md](../../docs/05-data.md).
