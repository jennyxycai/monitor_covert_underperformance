# Docs

Design notes for the project, in reading order. They follow **revision 1** of the proposal:

- [Detecting distributed underperformance in AI research agents](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.1qs1gi28depo) (Google Doc, tab "revision 1"), with its [timeline](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.m8197c17h00a) and [literature search](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.y3xuq4fus1dm) tabs.

Earlier drafts, kept for reference only: the [first draft](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.0) (tab "draft") and the [detailed proposal sections](https://claude.ai/artifact/HpsDmmyxKPMjTXfLHZyK7B) (Claude Doc). Revision 1 replaced their staged cross-run monitor with a comparison of three monitors; see [01 Overview](01-overview.md#what-changed-from-the-first-draft).

When a doc and the proposal disagree, the proposal wins; update the doc. Numbers marked "pick" are choices made for the scaffold, not results, and the proposal fixes most of them in week 1.

| # | Doc | What it covers |
|---|---|---|
| 01 | [Overview](01-overview.md) | The problem, research questions and hypotheses, deliverables, what changed |
| 02 | [Definitions](02-definitions.md) | Covert shortfall, run, matched group, gap, conditions, flag, false alarm, budget |
| 03 | [Monitors](03-monitors.md) | The three monitors, what each reads, calibration, the common budget |
| 04 | [Experiments](04-experiments.md) | Experiment 1 (monitor comparison), 2 (reasoning access), 3 (diffuse vs concentrated) |
| 05 | [Data](05-data.md) | The Nanda 2026 release, induced runs, synthetic runs, the run format |
| 06 | [Judge](06-judge.md) | The run judge, the collective judge, the rubric grader, model choice, checks |
| 07 | [Evaluation](07-evaluation.md) | Primary metric, calibration, held-out tasks, masked framing, analyses |
| 08 | [Risks](08-risks.md) | Limitations and risks, with mitigations |
| 09 | [Timeline](09-timeline.md) | Weeks 1 to 4 mapped to the repo, open decisions |
| 10 | [References](10-references.md) | Every source, with links |

Add new docs with the next free number, and add them to this table.
