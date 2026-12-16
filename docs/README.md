# Docs

Design notes for the project, in reading order. They condense the two proposal drafts:

- [Proposal sections: scalable oversight for distributed covert underperformance](https://claude.ai/artifact/HpsDmmyxKPMjTXfLHZyK7B) (Claude Doc, the detailed version)
- [Proposal - Scalable Oversight for Distributed Covert Underperformance](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit) (Google Doc, the first draft and its literature search)

When a doc and a proposal disagree, the proposal wins; update the doc. Numbers marked "pick" are choices made in the proposal, not results.

| # | Doc | What it covers |
|---|---|---|
| 01 | [Overview](01-overview.md) | The problem, the goal, research questions, deliverables |
| 02 | [Definitions](02-definitions.md) | Run, slice, reference, gap, covert, distributed, honest run |
| 03 | [Monitor design](03-monitor-design.md) | Pipeline, alert rule, statistics, what the monitor may see |
| 04 | [Build stages](04-build-stages.md) | Stages 1a to 7, when to move on, what to change when a test fails |
| 05 | [Data](05-data.md) | Data sources, planted runs, honest runs, annotations, file format |
| 06 | [Judge](06-judge.md) | Monitor judge vs rubric grader, codebook signals, validation |
| 07 | [Evaluation](07-evaluation.md) | Splits, test design, baselines, metrics, input ablation |
| 08 | [Risks and impact](08-risks-and-impact.md) | What can go wrong and who can use the result |
| 09 | [Roadmap](09-roadmap.md) | To-dos, budget summary, open questions |
| 10 | [References](10-references.md) | Every source, with links |

Add new docs with the next free number, and add them to this table.
