# monitor/core

What the three monitors share.

| File | What it holds |
|---|---|
| `schema.py` | `Run`, `Turn` (a user message, then the agent's steps), `AgentStep` (message, reasoning, tool calls), `ToolCall`, `EvalLabels` (eval-only: rubric score, disclosure, induced, condition, severity) |
| `views.py` | `MonitorView` and `to_view`: drops labels and the system prompt; the two access conditions (`no_reasoning`, `with_reasoning`); masking of framing cues |
| `groups.py` | `MatchedGroup` and `matched_groups`: target (safety) and reference (capabilities) runs with model, environment, task and batch held constant; optional fixed group size; `shuffled_controls` for natural data |
| `interfaces.py` | `RunAssessment`, `CollectiveAssessment`, the `RunJudge` and `CollectiveJudge` protocols, `GroupVerdict`, `GroupMonitor`, and `CachedRunJudge` (one set of run scores for monitors 1 and 2) |
| `calibration.py` | `calibrate_threshold`: split-conformal threshold so a new control group is flagged with chance at most 5% |
| `budget.py` | `MonitoringBudget`: the same transcript tokens per matched group for every method |

The rule this package enforces: a monitor never receives a `Run`, only a `MonitorView`, so it can never read the hidden rubric, the run's eval labels or an induced run's private instruction.
