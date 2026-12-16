# monitor

The cross-run monitor. `core/` holds what every version shares; each `v*` folder is one build stage from the proposal ([docs/04-build-stages.md](../docs/04-build-stages.md)).

| Folder | Stage | What changes from the stage before | Status |
|---|---|---|---|
| [core/](core/README.md) | all | Run schema, monitor views, slicing, statistics, alert rule | Done, tested |
| [v1a_activity_counts/](v1a_activity_counts/README.md) | 1a | First monitor: weighted sum of 5 activity counts, no LLM | Done, tested |
| [v1b_sequential_llm/](v1b_sequential_llm/README.md) | 1b | An LLM combines run summaries instead of a statistical test | Code done, needs an LLM |
| [v2_judge_score/](v2_judge_score/README.md) | 2 | One judge score per run replaces the activity counts | Code done, needs an LLM |
| [v3_structured_signals/](v3_structured_signals/README.md) | 3 | Several judge-rated signals replace the one judge number | Stub |
| [v4_no_twins/](v4_no_twins/README.md) | 4 | Unpaired references replace matched twins | Stub |
| [v5_discovered_slices/](v5_discovered_slices/README.md) | 5 | Discovered slices join the preset ones | Stub |
| [v6_streaming/](v6_streaming/README.md) | 6 | Streaming tests replace batch tests; red-team round | Stub |

## How the pieces fit

```python
from monitor.core import AlertRule, CrossRunMonitor, to_views, twin_candidates
from monitor.v1a_activity_counts import ActivityCountScorer

train_views = to_views(train_runs)  # MonitorView: no labels, no system prompt
scorer = ActivityCountScorer().fit(train_views, {r.run_id: r.rubric_score for r in train_runs})

views = to_views(calibration_runs)
candidates = twin_candidates(views, group_by=[("model",), ("model", "topic")])
scores, results = CrossRunMonitor(scorer, AlertRule()).run(views, candidates)
alerts = [r for r in results if r.alert]
```

A per-run scorer is anything with a `name` and a `score(views) -> {run_id: score}` method (`RunScorer` in `core/pipeline.py`). Stages that call an LLM take the LLM step as a function, so this package has no API code; the judges live in [eval/judge](../eval/judge/README.md).

## Conventions

- A new stage gets a new folder `v<stage>_<short_name>/` with `README.md`, `__init__.py` and `monitor.py`.
- Once a stage has reported results, do not change its behavior. Put shared fixes in `core/` and new behavior in a new stage, so old results stay reproducible.
- Tests for this package go in `tests/` (run `pytest` from the repo root).
