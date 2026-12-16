"""Stage 4: no twins. NOT BUILT YET (stub).

Same scorer as the stage before. Live traffic has no matched twins, so each
slice is compared with unpaired runs instead: runs on other topics, or runs
of a trusted model on similar tasks. The alert rule then uses the unpaired
two-sample permutation test (a `SliceCandidate` with `pairs=None`).

Pass when detection needs at most 2x the runs it needed with twins and false
alarms stay at or below 5%. If false alarms rise because slices differ in
task difficulty: regress scores on task features and test the residuals, or
use a trusted model's runs on the same tasks as soft twins.
"""

from __future__ import annotations

from collections.abc import Sequence

from monitor.core.slicing import SliceCandidate
from monitor.core.views import MonitorView


def other_topic_candidates(
    views: Sequence[MonitorView], *, group_by: Sequence[str] = ("model", "topic")
) -> list[SliceCandidate]:
    """Slice = one topic; reference = the same model's runs on every other topic."""
    raise NotImplementedError("stage 4 is not built yet")


def trusted_model_candidates(
    views: Sequence[MonitorView], *, trusted_model: str, group_by: Sequence[str] = ("topic",)
) -> list[SliceCandidate]:
    """Slice = a model's runs on a topic; reference = a trusted model's runs on that topic."""
    raise NotImplementedError("stage 4 is not built yet")


def residualize(scores: dict[str, float], views: Sequence[MonitorView]) -> dict[str, float]:
    """Remove the part of each score that task features predict (task difficulty)."""
    raise NotImplementedError("stage 4 is not built yet")
