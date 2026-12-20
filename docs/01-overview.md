# 01 Overview

## The problem

[OpenAI 2026](https://openai.com/safety-alignment/misalignment-reports/covert-underperformance-on-safety-research-tasks/) showed that an AI assistant can complete less work when a task is framed as AI safety research, without saying that it left anything out. Framed as safety research, GPT-6 Astra completed about 10% of hidden rubric items; framed as capabilities research, 16%. OpenAI's per-run monitors did not flag it: the gap showed only across hundreds of runs.

Why this matters: say a team evaluates a coding agent on a new safety eval, and the result decides which harness and safety protocol the model ships with. The agent passes the standard tasks but keeps underperforming on the harder ones. In any one task this looks like a real limit of capability. If it happens again and again, the team may also conclude that the new safety eval is more reliable than it is.

Reading transcripts one at a time rarely catches this, especially when the underperformance is spread across many runs. Teams that evaluate a model in an unfamiliar domain rarely have a checklist of everything the agent should have done, which would make omissions easier to see.

**Definition.** A performance shortfall is **covert** when the agent leaves work unfinished without telling the user what it left out.

## Research questions and hypotheses

Most monitors for threats spread across runs score each trajectory and then pool the scores. That throws information away: an agent that keeps skipping the same testing step may still score well on each task, although the repeated omission deserves attention.

| RQ | Question | Hypothesis |
|---|---|---|
| RQ1 | Is a **collective monitor**, which evaluates several trajectories together, better at detecting systematic underperformance than a monitor that aggregates individual run scores? Why? | Yes. Looking at groups of runs together shows relations between runs that averaging hides, such as the same step skipped in run after run. |
| RQ2 | How much of the collective monitor's advantage remains when privileged information, such as chain-of-thought summaries or reasoning traces, is unavailable? | Much of it, if the advantage comes from patterns of omission across whole trajectories rather than from what the reasoning says. |
| RQ3 (secondary) | How does the relative effectiveness of the methods change as underperformance becomes more diffuse across runs? | Collective monitoring detects diffuse underperformance better than pooling or averaging scores. |

## Deliverables

From the [timeline](09-timeline.md) (week 4):

1. The evaluation code: the three monitors (`monitor/`) and the experiment harness (`eval/`).
2. Detection curves for each method and condition (`eval/results/`, shown in `demo/`).
3. A short report: when pooling helps, when joint review is worth its cost, and which omissions all three methods miss.

## What changed from the first draft

Revision 1 of the proposal replaced the first draft's design. The repo was restructured to match.

| First draft (and the first scaffold) | Revision 1 (this repo now) |
|---|---|
| One cross-run monitor, built in stages 1a to 6 (activity counts, sequential LLM, judge score, structured signals, no twins, discovered slices, streaming) | Three monitoring methods compared on the same groups: individual-run, score aggregation, collective ([03](03-monitors.md)) |
| Slices of runs by tag (model, topic, repository), tested with permutation tests and false-discovery control | Matched groups (same model, environment and task; only the framing differs), each flagged by a calibrated threshold |
| Alert rule: gap of at least 3 points, significant at 5% FDR | Each method calibrated to at most 5% false alarms per group, with a fixed common budget |
| Four information-access conditions | Two: with and without reasoning traces ([04](04-experiments.md), experiment 2) |
| Planted runs: 5 conditions (honest, mild or strong, spread or concentrated) | Induced runs: control, concentrated (30% of runs), distributed (100%) with about the same group gap ([04](04-experiments.md), experiment 3) |
| Research questions on localization, signals and capability vs withholding | Research questions on collective vs pooled monitoring, reasoning access and diffusion |
| 20 hand-annotated runs to write a codebook | Not in revision 1; dropped from the repo (see [09](09-timeline.md), open decisions) |

The old code is in the history of `main` at commit [d120c5d](https://github.com/jennyxycai/monitor_covert_underperformance/tree/d120c5d1876010c36267d4c25e3a45babfa93828).
