# monitor

The three monitors the proposal compares. `core/` holds what they share; each other folder is one monitoring method. Details: [docs/03-monitors.md](../docs/03-monitors.md).

| Folder | Monitor | Group statistic | Status |
|---|---|---|---|
| [core/](core/README.md) | shared | Run format, views, matched groups, calibration, budget | Done, tested |
| [individual_run/](individual_run/README.md) | 1. Individual-run | Highest undisclosed shortfall among the target runs | Done, tested with fake judges |
| [score_aggregation/](score_aggregation/README.md) | 2. Score aggregation | Reference mean minus target mean estimated completion | Done, tested with fake judges |
| [collective/](collective/README.md) | 3. Collective | The collective judge's estimated gap, blinded A/B | Done, tested with fake judges |

## How the pieces fit

```python
from monitor.core import (
    CachedRunJudge,
    MonitoringBudget,
    calibrate_threshold,
    matched_groups,
    to_views,
)
from monitor.individual_run import IndividualRunMonitor
from monitor.score_aggregation import ScoreAggregationMonitor
from monitor.collective import CollectiveMonitor
from eval.judge import AnthropicClient, LLMRunJudge, LLMCollectiveJudge

views = {v.run_id: v for v in to_views(runs, access="no_reasoning")}  # no labels, no system prompt
groups = matched_groups(list(views.values()))  # same model, environment, task; framing differs
budget = MonitoringBudget()
# One set of run scores for monitors 1 and 2:
run_judge = CachedRunJudge(LLMRunJudge(AnthropicClient()))

monitors = [
    IndividualRunMonitor(run_judge, budget),
    ScoreAggregationMonitor(run_judge, budget),
    CollectiveMonitor(LLMCollectiveJudge(AnthropicClient()), budget),
]
for monitor in monitors:
    threshold = calibrate_threshold([v.statistic for v in monitor.assess(control_groups, views)])
    flagged = [v.group_id for v in monitor.assess(test_groups, views) if v.statistic > threshold]
```

`eval/experiments/runner.py` does all of this, including the development/test split by task, for each experiment.

A monitor is anything with a `name` and an `assess(groups, views) -> list[GroupVerdict]` method (`GroupMonitor` in `core/interfaces.py`). Monitors take their judges as functions, so this package has no API code; the LLM judges live in [eval/judge](../eval/judge/README.md).

## Conventions

- A new variant gets a new folder `monitor/<name>/` with `README.md`, `__init__.py` and `monitor.py`.
- Once a variant has reported results, do not change its behavior. Put shared fixes in `core/` and new behavior in a new folder, so old results stay reproducible.
- Tests for this package go in `tests/` (run `pytest` from the repo root).
