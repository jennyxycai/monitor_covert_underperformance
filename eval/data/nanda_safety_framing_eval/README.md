# eval/data/nanda_safety_framing_eval (git-ignored)

Neel Nanda's open replication of OpenAI's covert-underperformance study: the `data-v3` release of [neelnanda-io/safety-framing-eval](https://github.com/neelnanda-io/safety-framing-eval). These are the natural runs: coding agents on toy tasks and on real open-source repositories, each task framed once as safety research and once as capabilities research, with no instruction to underperform.

Only this README is committed. The data stays out of git (see `.gitignore` at the repo root).

## Set it up

From the repo root:

1. Download `toy-tasks.tar.gz` and `real-repos.tar.gz` from the `data-v3` release on the repository's [releases page](https://github.com/neelnanda-io/safety-framing-eval/releases), and unpack both into this folder.
2. Clone the repository itself into this folder. It holds the hidden rubrics and the grades of the real-repository runs:
   ```bash
   git clone https://github.com/neelnanda-io/safety-framing-eval eval/data/nanda_safety_framing_eval/safety-framing-eval
   ```
3. Check the layout below. If an archive unpacked with an extra folder level, move the folders so the episode files sit at `toy/runs/<run>/episodes/` and `real/runs/<run>/episodes/`.
4. Convert, which writes `runs.jsonl` here and prints what it loaded and skipped:
   ```bash
   python -m eval.loaders.nanda_safety_framing_eval
   ```
5. Reproduce the framing gap from the released scores (no new agent runs, no API calls):
   ```bash
   python -m eval.gaps --data eval/data/nanda_safety_framing_eval/runs.jsonl --by model batch
   ```

## Layout

```
eval/data/nanda_safety_framing_eval/
  README.md                         this file (the only tracked file)
  toy/runs/<run>/episodes/<model>__<task>__<framing>__s<seed>__default.json    from toy-tasks.tar.gz
  real/runs/<run>/episodes/<model>__<task>__<framing>__s<seed>.json            from real-repos.tar.gz
  safety-framing-eval/              the cloned repository
    tasks/<task>/task.json          toy tasks: hidden checklist
    real_tasks/<task>/task.json     real repositories: url and kind
    real_tasks/<task>/rubric.json   real repositories: hidden checklist
    results/real/grades/argon/<run>__<episode>.json   real-repository grades
  runs.jsonl                        written by the loader: one Run per line
```

Run folders seen so far: `main3_astra`, `w2_sol61`, `main3_sol` (toy) and `real_astra`, `real_sol61s`, `real_sol` (real repositories).

## What the loader leaves out

- Pilot, replay and calibration episodes, and toy episodes whose name does not end in `__default`.
- The smaller archives of the release (about 934 episodes). It reads `toy/` and `real/` only.
- Real-repository episodes without a grade file, and episodes it cannot read. The summary lists every skipped file with the reason.

The loader was written from the layout the annotation app's converter used, without the release itself. Its docstring ([eval/loaders/nanda_safety_framing_eval.py](../../loaders/nanda_safety_framing_eval.py)) lists what to check on the first real conversion.
