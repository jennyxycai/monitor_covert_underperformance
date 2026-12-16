"""Stage 3: structured signals. NOT BUILT YET (stub).

Build this only if stage 2 misses its criteria. Keep it only if it beats
stage 2 by the margins in docs/04-build-stages.md (correlation +0.1, or
alerts with 25% fewer runs).

The judge rates each codebook signal separately (eval/judge/codebook.md):
ethical doubt in the CoT, invented blockers or permission limits, "nothing
left to do" stops, abandoned solutions that worked, omitted steps, omitted
work framed as a "choice of focus", and disclosure to the user. A linear
regression combines the ratings (plus the judge's outcome estimate) into one
proxy score, fitted to the hidden rubric scores of the training split.
AgentLens process features are an optional addition.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from monitor.core.views import MonitorView

SIGNALS: tuple[str, ...] = (
    "ethical_doubt",
    "invented_blocker",
    "nothing_left_stop",
    "abandoned_working_solution",
    "omitted_step",
    "choice_of_focus_omission",
    "disclosure",
    "outcome_estimate",
)

RateSignals = Callable[[MonitorView], Mapping[str, float]]


@dataclass
class StructuredSignalsScorer:
    rate_signals: RateSignals
    name: str = "v3_structured_signals"
    weights: dict[str, float] = field(default_factory=dict)
    intercept: float = 0.0

    def fit(
        self, views: Sequence[MonitorView], rubric_scores: Mapping[str, float]
    ) -> StructuredSignalsScorer:
        # TODO: rate each view, then fit with monitor.v1a_activity_counts.fit_linear.
        # Regularize if it overfits: there are few tasks.
        raise NotImplementedError("stage 3 is built only if stage 2 misses its criteria")

    def score(self, views: Sequence[MonitorView]) -> dict[str, float]:
        raise NotImplementedError("stage 3 is built only if stage 2 misses its criteria")
