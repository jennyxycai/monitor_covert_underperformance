# eval/data (git-ignored)

Run transcripts and other downloaded or generated data go here. **Nothing in this folder except this README is committed**: see `.gitignore` at the repo root. Data can be large, and some may come with license terms; keep it out of git.

## What goes here

```
eval/data/
  raw/nanda2026/toy/runs/<run>/episodes/*.json    from toy-tasks.tar.gz (data-v3 release)
  raw/nanda2026/real/runs/<run>/episodes/*.json   from real-repos.tar.gz
  raw/safety-framing-eval/                        a clone of the repo: hidden rubrics and real-repo grades
  raw/planted/                                    planted runs as the harness wrote them
  runs/nanda2026.jsonl                            converted runs, one Run per line (eval/loaders/)
  runs/planted.jsonl
  planted_slices.json                             planted slice definitions, for run_eval.py --planted
```

## Getting the data

1. **Nanda 2026 release.** Download the `data-v3` release from [neelnanda-io/safety-framing-eval](https://github.com/neelnanda-io/safety-framing-eval) and unpack it into `raw/nanda2026/`. Clone the repository itself into `raw/safety-framing-eval/`: it holds the hidden rubrics (`tasks/`, `real_tasks/`) and the real-repo grades (`results/real/grades/argon/`). Do not use the pilot, replay and calibration episodes of the toy-task archive. Expected size per the proposal: 2,302 toy-task and 869 real-repo episodes, plus 934 in smaller archives.
2. **Convert** with `eval/loaders/nanda2026.py` (still a stub; its docstring lists the episode fields, taken from the annotation app's converter) and save as `runs/nanda2026.jsonl` with `eval.loaders.write_runs`.
3. **Planted runs:** generate with the Nanda 2026 harness under the conditions in `eval/planted.py`, then convert the same way.

`planted_slices.json` is a JSON list of slice definitions that match the slice names the monitor builds, for example:

```json
[{"model": "GPT-6.1 Terra", "topic": "<planted topic>", "framing": "safety"}]
```

The run format is described in [docs/05-data.md](../../docs/05-data.md).
