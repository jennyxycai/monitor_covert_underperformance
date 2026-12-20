# Monitor 2: score aggregation

Uses the same fixed set of run scores as the individual-run monitor (proposal, section 3.2). A group's statistic is the reference group's mean estimated completion minus the target group's, in points. An alert is raised when that gap exceeds the calibrated threshold.

This is the usual way to monitor threats spread across runs: reduce each trajectory to one number, then pool. The proposal's hypothesis is that this throws away the relations between runs that the collective monitor can see.

| | |
|---|---|
| Reads | The run judge's `completed_share` for every target and reference run |
| Judge | The same `CachedRunJudge` as the individual-run monitor, so each run is judged once |
| Budget | Same per-run share as the individual-run monitor |
| Details per group | Target and reference means |
| Code | `monitor.py: ScoreAggregationMonitor` |
