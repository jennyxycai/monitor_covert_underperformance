# eval/data (git-ignored)

Run transcripts and other downloaded or generated data go here. **Nothing in this folder except the READMEs is committed**: see `.gitignore` at the repo root. Data can be large, and some may come with license terms; keep it out of git.

## What goes here

```
eval/data/
  nanda_safety_framing_eval/     Neel Nanda's release (natural runs): its own README says what goes where
    toy/  real/                  the unpacked archives of the data-v3 release
    safety-framing-eval/         a clone of the repo: hidden rubrics and real-repo grades
    runs.jsonl                   the converted runs: one Run per line
  raw/induced/                   induced runs as the harness wrote them
  runs/induced.jsonl             induced runs (control, concentrated, distributed), converted
```

Keep natural and induced runs in separate files: the proposal evaluates them separately.

## Getting the data

1. **Nanda 2026 release (natural runs).** Follow [nanda_safety_framing_eval/README.md](nanda_safety_framing_eval/README.md): download, unpack, then `python -m eval.loaders.nanda_safety_framing_eval`, which writes `nanda_safety_framing_eval/runs.jsonl`.
2. **Induced runs.** Run the Nanda 2026 harness with the private instructions in [eval/induced/instructions/](../induced/README.md), one batch per condition, and convert the same way into `runs/induced.jsonl`. Set `labels.condition`, `labels.induced` and `labels.severity` on every run, and give each condition's runs their own `batch` id.

The run format is described in [docs/05-data.md](../../docs/05-data.md).
