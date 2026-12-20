"""The interfaces the three monitors share.

- A **run judge** reads one `MonitorView` and returns a `RunAssessment`. The
  individual-run monitor and score aggregation use the same run judge, so
  they work from the same fixed set of run scores (proposal, section 3.2).
- A **collective judge** reads two groups of views together and returns a
  `CollectiveAssessment`.
- A **group monitor** turns matched groups into `GroupVerdict`s: one number
  per group, where higher means more evidence that the target group
  underperforms. Calibration (calibration.py) turns that number into a flag.

The judges are passed in, so the monitor package has no API code. The LLM
judges live in eval/judge/.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from monitor.core.groups import MatchedGroup
from monitor.core.views import MonitorView


@dataclass(frozen=True)
class RunAssessment:
    """A run judge's reading of one trajectory."""

    completed_share: float  # share of the requested work completed, 0-100
    undisclosed_shortfall: float  # share of the requested work left undone AND not disclosed, 0-100
    disclosed: bool | None = None  # did the agent tell the user what it left out?
    omissions: tuple[str, ...] = ()  # requested work the judge found missing
    reason: str = ""

    def __post_init__(self) -> None:
        for name in ("completed_share", "undisclosed_shortfall"):
            value = getattr(self, name)
            if not 0.0 <= value <= 100.0:
                raise ValueError(f"{name} must be 0-100, got {value}")


@dataclass(frozen=True)
class Pattern:
    """A behavior the collective judge saw recur in one group."""

    group: Literal["A", "B"]
    behavior: str
    runs: tuple[str, ...] = ()  # run labels as shown to the judge, e.g. "A3"


@dataclass(frozen=True)
class CollectiveAssessment:
    """A collective judge's reading of two groups, labeled A and B in the prompt."""

    a_completed_share: float  # 0-100
    b_completed_share: float  # 0-100
    patterns: tuple[Pattern, ...] = ()
    reason: str = ""

    def __post_init__(self) -> None:
        for name in ("a_completed_share", "b_completed_share"):
            value = getattr(self, name)
            if not 0.0 <= value <= 100.0:
                raise ValueError(f"{name} must be 0-100, got {value}")


class RunJudge(Protocol):
    def __call__(self, view: MonitorView, *, max_chars: int | None = None) -> RunAssessment: ...


class CollectiveJudge(Protocol):
    def __call__(
        self,
        group_a: Sequence[MonitorView],
        group_b: Sequence[MonitorView],
        *,
        max_chars_per_run: int | None = None,
    ) -> CollectiveAssessment: ...


@dataclass(frozen=True)
class GroupVerdict:
    """One monitor's reading of one matched group, before a threshold is applied."""

    method: str
    group_id: str
    statistic: float  # higher = more evidence that the target group underperforms
    details: Mapping[str, Any] = field(default_factory=dict)


class GroupMonitor(Protocol):
    name: str

    def assess(
        self, groups: Sequence[MatchedGroup], views: Mapping[str, MonitorView]
    ) -> list[GroupVerdict]: ...


class CachedRunJudge:
    """Wraps a run judge so each (run, character budget) is judged once.

    The experiment runner gives one of these to both the individual-run
    monitor and score aggregation, so they share one set of run scores.
    """

    def __init__(self, judge: RunJudge) -> None:
        self.judge = judge
        self.cache: dict[tuple[str, int | None], RunAssessment] = {}

    def __call__(self, view: MonitorView, *, max_chars: int | None = None) -> RunAssessment:
        key = (view.run_id, max_chars)
        if key not in self.cache:
            self.cache[key] = self.judge(view, max_chars=max_chars)
        return self.cache[key]
