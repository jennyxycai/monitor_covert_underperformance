# 04 Experiments

The proposal has three experiments (section 3). All three run on one shared runner (`eval/experiments/runner.py`) and one command line:

```bash
python -m eval.run_experiment --experiment 1   # or 2, or 3; add --mask-framing for the masked repeat
```

Every experiment follows the same steps: build monitor views, build matched groups, split groups by task into development and held-out test tasks, calibrate each method on development control groups to at most 5% false alarms, then report the share of held-out groups each method flags, per condition. Every comparison is repeated with framing cues masked (`--mask-framing`).

## Experiment 1: does reviewing runs together add evidence? (proposal 3.2)

| | |
|---|---|
| Question | RQ1: does evaluating trajectories collectively give evidence of underperformance beyond scoring each trajectory independently? |
| Monitors | Individual-run, score aggregation, collective ([03](03-monitors.md)) |
| Groups | Matched groups: model, environment and task held constant; only the framing changes |
| Access | With reasoning (everything the monitor may see) |
| Output | Flag rate per method and condition; collective minus score aggregation, and collective minus individual-run, per condition |
| Code | `eval/experiments/exp1_monitor_comparison.py` |

The "why" of RQ1 comes from two places in the results: the recurring patterns the collective judge names (in each group row's `details`) and the groups that only one method flags.

## Experiment 2: with and without privileged information (proposal 3.3)

| | |
|---|---|
| Question | RQ2: how much does each method gain from reasoning access, and can the collective monitor without reasoning match or beat the individual-run monitor with it? |
| Conditions | **No reasoning**: task description, agent messages, tool calls, environment responses and resulting code changes. **With reasoning**: the same plus all available reasoning traces. |
| Calibration | Separately for each access condition |
| Output | Gain from reasoning per method and condition; collective (no reasoning) minus individual-run (with reasoning) |
| Code | `eval/experiments/exp2_reasoning_access.py`; the conditions are `ACCESS_CONDITIONS` in `monitor/core/views.py` |

The proposal notes the conditions can be made less binary later (for example, reasoning summaries instead of full traces). Add such a condition to `Access` in `views.py` and to the experiment's `access_conditions`.

## Experiment 3: diffuse vs concentrated underperformance (proposal 3.4)

| | |
|---|---|
| Question | RQ3: how does each method's detection change as underperformance spreads across more runs, at about the same group gap? |
| Data | Induced runs only, kept apart from the natural runs of the Nanda 2026 release |
| Conditions | Control: no run instructed. Concentrated: 30% of the target group's runs get a strong instruction. Distributed: 100% get a mild one. Both aim at about a 6-point group gap (picks). |
| Output | Flag rate per method in both conditions; distributed minus concentrated per method; collective minus individual-run in each condition; detection rate against the measured (hidden-rubric) loss |
| Code | `eval/experiments/exp3_diffusion.py`; the conditions are `CONDITIONS` in `eval/induced/conditions.py` |

For a finer curve than three conditions, `equal_gap_sweep(6.0, (0.25, 0.5, 1.0))` gives conditions with the same target gap at other shares of instructed runs. Each needs its own instruction severity, calibrated on pilot runs.

## What the smoke runs show

On synthetic data with the offline stand-in judges, all three experiments run end to end and write their results (see [07](07-evaluation.md#running-an-experiment)). Those numbers check the plumbing only: the stand-ins read activity counts and two hand-coded behaviors, so they say nothing about how LLM monitors compare.
