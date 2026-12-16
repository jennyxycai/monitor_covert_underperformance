"""The cross-run monitor: per-run scorer + run grouper + alert rule.

Every monitor version plugs a different piece into this frame. Stages 1a, 2
and 3 change the per-run scorer; stage 4 changes how references are built;
stage 5 changes how slices are proposed; stage 6 changes the test.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from monitor.core.alert import AlertRule, SliceResult, evaluate_slices
from monitor.core.slicing import SliceCandidate
from monitor.core.views import MonitorView


class RunScorer(Protocol):
    """Gives each run one proxy score on the rubric's 0-100 scale."""

    name: str

    def score(self, views: Sequence[MonitorView]) -> dict[str, float]: ...


@dataclass
class CrossRunMonitor:
    scorer: RunScorer
    rule: AlertRule = field(default_factory=AlertRule)

    def run(
        self, views: Sequence[MonitorView], candidates: Sequence[SliceCandidate]
    ) -> tuple[dict[str, float], list[SliceResult]]:
        """Score every run, then test every candidate slice."""
        scores = self.scorer.score(views)
        return scores, evaluate_slices(candidates, scores, self.rule)
