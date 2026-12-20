# 09 Timeline

The four weeks from the proposal's [timeline tab](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.m8197c17h00a), mapped to the repo.

## Week 1: reproduce, measure noise, pilot, fix the plan

> Reproduce a published framing comparison, estimate run-to-run variation and pilot the intervention. Use those estimates to fix group size, repetitions and the analysis plan before testing.

- [x] Write the Nanda 2026 loader (`eval/loaders/nanda_safety_framing_eval.py`).
- [ ] Download the release into `eval/data/nanda_safety_framing_eval/` ([README](../eval/data/nanda_safety_framing_eval/README.md)) and convert it: `python -m eval.loaders.nanda_safety_framing_eval`. Read the summary it prints: skipped files, tasks with both framings, reasoning types, transcript lengths.
- [ ] Reproduce a published framing comparison on the hidden rubric: `python -m eval.gaps --data eval/data/nanda_safety_framing_eval/runs.jsonl --by model batch`. Compare with the release's own numbers (for example Astra's real-repo gap).
- [ ] Estimate run-to-run variation from the same command's pooled SD.
- [ ] Pilot the private instructions (`eval/induced/instructions/`) on a few tasks; tune the wording until the mild and strong drops are near their targets (6 and 20 points; picks).
- [ ] Measure transcript lengths; set `MonitoringBudget.tokens_per_group`.
- [ ] Fix and write down: group size (runs per side), repetitions, number of development and test tasks, the masked term list, the judge model. Enough development tasks for calibration ([03](03-monitors.md#calibration)).
- [ ] Read 20 to 30 outputs of each judge prompt by hand on pilot runs.

## Week 2: generate controlled runs, check gaps, calibrate

> Generate the controlled runs, check the realized gaps and calibrate the three monitoring methods on separate development data.

- [ ] Generate the induced runs: control, concentrated, distributed, one batch each; convert to `eval/data/runs/induced.jsonl`. Remove overt runs (the runner does it and reports the count).
- [ ] Check the realized gaps per condition (`realized_gaps` in `metrics.json`, or `python -m eval.gaps --by model batch`).
- [ ] `--dry-run`, then run experiment 1 with `--judge anthropic` on a few tasks (`--max-tasks 2`); check costs in `metrics.json` (`usage`).
- [ ] Calibrate the three methods on development control groups (the runner does it per experiment and access condition).

## Week 3: freeze, test on held-out tasks, check transfer

> Freeze the methods, evaluate them on held-out tasks and check whether the findings carry over to the released framing experiments.

- [ ] Freeze prompts, budget and thresholds. Run experiments 1, 2 and 3 on the held-out tasks, each with and without `--mask-framing`.
- [ ] Run the frozen methods on the natural Nanda 2026 groups; compare flag rates with the measured gaps.
- [ ] Read the groups that no method flags (`missed_by_all`).

## Week 4: release

> Release the evaluation code, detection curves and a short report describing when pooling helps, when joint review justifies its cost and which omissions all three methods miss.

- [ ] Plot detection rate against measured loss per method and condition (`detection_by_loss`), and flag rates with intervals.
- [ ] Point the demo at the real results (`--export-demo`).
- [ ] Write the report.

## Open decisions

| Decision | Why it matters | Default in the repo |
|---|---|---|
| Group size and number of tasks | Sets detection power and how well the 5% calibration carries over | 10 runs per side in the synthetic data; real data uses all runs of a model, task and batch unless `--group-size` is set |
| Individual-run monitor's group rule | "Any run over the threshold" vs "at least m runs" changes its false-alarm behavior | Any run (`--min-flagged-runs 1`) |
| What the budget counts | Tokens per matched group, the same for every method; the run judge reads both sides because score aggregation needs them | 150,000 tokens per matched group (pick) |
| Which models make the induced runs, and the judge's family | A judge from the agents' family may grade them too kindly | Claude judge; agents in the release are mostly OpenAI models |
| Severity targets | Concentrated and distributed should have about the same realized gap | Mild 6, strong 20 points per instructed run (picks) |
| Hand annotation | The first draft planned 20 hand-annotated runs to write a codebook; revision 1 does not mention them | Dropped; reading judge outputs by hand in week 1 replaces it |
| Less binary access conditions | The proposal suggests varying reasoning access more finely | Two conditions; add more in `views.py` |
