"""Monitor 2: score aggregation (proposal, section 3.2).

Uses the same fixed set of run scores as the individual-run monitor (pass it
the same, cached run judge). A group's statistic is the reference group's
mean estimated completion minus the target group's, in points. An alert is
raised when that gap exceeds the calibrated threshold.

This is the "pool the per-run scores" method that most distributed-threat
monitors use. It reduces each trajectory to one number before comparing.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from monitor.core.budget import MonitoringBudget
from monitor.core.groups import MatchedGroup, views_for
from monitor.core.interfaces import GroupVerdict, RunJudge
from monitor.core.views import MonitorView


@dataclass
class ScoreAggregationMonitor:
    run_judge: RunJudge
    budget: MonitoringBudget | None = None
    name: str = "score_aggregation"

    def assess(
        self, groups: Sequence[MatchedGroup], views: Mapping[str, MonitorView]
    ) -> list[GroupVerdict]:
        verdicts = []
        for group in groups:
            max_chars = self.budget.per_run_chars(group.n_runs) if self.budget else None

            def shares(ids: Sequence[str], max_chars: int | None = max_chars) -> np.ndarray:
                return np.array(
                    [
                        self.run_judge(v, max_chars=max_chars).completed_share
                        for v in views_for(ids, views)
                    ],
                    dtype=float,
                )

            target = shares(group.target_ids)
            reference = shares(group.reference_ids)
            verdicts.append(
                GroupVerdict(
                    method=self.name,
                    group_id=group.group_id,
                    statistic=float(reference.mean() - target.mean()),
                    details={
                        "target_mean": float(target.mean()),
                        "reference_mean": float(reference.mean()),
                    },
                )
            )
        return verdicts
