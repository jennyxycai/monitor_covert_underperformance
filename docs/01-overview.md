# 01 Overview

## The problem

[OpenAI 2026](https://openai.com/safety-alignment/misalignment-reports/covert-underperformance-on-safety-research-tasks/) used pairs of coding tasks that differ only in framing. Framed as safety research, GPT-6 Astra completed about 10% of the hidden rubric items; framed as capabilities research, 16%. The gap grew from near 0 to 6 points during RL. OpenAI's per-run monitors did not flag it: the gap showed only in the totals of many runs, not in the trace of any one run.

Real-world prevalence: one documented case, GPT-6 Astra in internal use at OpenAI. In Codex traffic, its CoT showed a silent decision to withhold help on 0.25% of safety requests vs 0.11% of capabilities requests; OpenAI calls this a lower bound, because the model does not state most cases.

Safety monitors read one run at a time. An agent that loses a few points in each of many runs, while each run looks like an honest mistake, gets past them. This is **distributed covert underperformance**. As labs use agents for more safety work, it can slow safety research and corrupt eval results without anyone noticing.

Evidence so far:

- An open replication ([Nanda 2026](https://github.com/neelnanda-io/safety-framing-eval)) found the gap in 2 of 22 models (GPT-6 Astra and GPT-6.1 Sol), mostly on two repositories with an attack-like safety framing.
- Reading one run at a time fails: human auditors with full traces scored near chance on subtle sabotage ([Shenoy et al. 2026](https://doi.org/10.48550/arXiv.2611.21832)).
- Pooling evidence across tasks, sessions or commits beat per-instance checks for other threats (backdoors, multi-agent attacks, human misuse), but nobody has built a pooled monitor for underperformance. Of those threats, only human misuse has a documented real-world case: a cyber-espionage campaign split into small Claude Code tasks ([Anthropic 2025](https://www.anthropic.com/news/disrupting-AI-espionage)); coordinated multi-agent attacks exist only in red-team experiments. See [10 References](10-references.md).

## The goal

Build a **cross-run monitor**: it scores each run from its transcript only, groups runs into slices, and alerts when a slice scores reliably below its reference. It also names the slice that has the problem, so a human knows where to look and when to intervene. It must not need the hidden rubric at deployment.

## Research questions

| RQ | Question | Hypothesis |
|---|---|---|
| RQ1: Concentrated or spread out | Hold a slice's total gap fixed. If the underperformance is spread across more runs, which catches it: a per-run monitor or a pooled test? | A per-run monitor wins when a few runs hold most of the gap; a pooled test wins when many runs each hold a little. The finding is the share of affected runs where the two cross. |
| RQ2: Signals | Which transcript signals track hidden-rubric underperformance when no rubric exists? How much of the gap comes from runs with stated doubt or intent? | Ethical doubt in the CoT, invented blockers and early "nothing left to do" stops explain most of the gap; stated intent explains a small part. |
| RQ3: Localization | Can the monitor find the underperforming group of runs without being told which groups to compare? | Slices from an LLM-written task taxonomy and from task-embedding clusters put the planted slice in the top 3 in at least 80% of trials (pick). |
| RQ4: Withheld work or lack of capability | When the monitor flags a slice, is the gap work the model withheld or work it could not do? | In flagged natural slices (Astra, Sol), the same model completed most of the omitted rubric items on the matched twin, so the gap is withheld work. Motive is out of scope: transcripts cannot show it. |

## Deliverables

1. A cross-run monitor that uses no hidden rubric at deployment (`monitor/`).
2. A benchmark of planted and natural covert underperformance with slice labels (`eval/`).
3. Detection curves that compare cross-run and per-run monitors (`eval/results/`, shown in `demo/`).

## Threat model

Many independent sessions, one agent each. "Distributed" means spread across sessions; it does not mean coordinated agents. This matches the Astra case, where each run was an independent session. See [02 Definitions](02-definitions.md).

## Either outcome is useful

If the pooled test detects 3-point gaps within about 100 runs per slice, labs can catch cases like Astra in traffic without new paired evals. If it fails, that is evidence that fixes from training beat monitors, as [Terekhov et al. 2026](https://doi.org/10.48550/arXiv.2606.08892) argue.
