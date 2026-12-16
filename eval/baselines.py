"""Baselines the monitor is compared with (docs/07-evaluation.md, "Baselines").

- B0 paired rubric comparison: compares the hidden rubric scores of matched
  twins (OpenAI's method). Upper bound; cannot run on real traffic.
- B1 per-run monitor: an LLM flags single transcripts; a slice alerts when its
  flag rate rises. The current method, which the proposal must beat.
- B2 metadata only: run length, tool calls and tokens across slices, no judge.
  Checks that the judge adds value to cheap counts.
- B3 Bayesian pooling: a credence per slice, updated after each run, as in the
  macro-protocol of Wen et al. 2024. The nearest published pooling method.

B0 is also the "ceiling check": if the rubric scores themselves do not show
a gap, no monitor can find it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from monitor.core.alert import AlertRule, SliceResult, evaluate_slices
from monitor.core.schema import Run
from monitor.core.slicing import SliceCandidate


def rubric_scores(runs: Sequence[Run]) -> dict[str, float]:
    return {r.run_id: r.rubric_score for r in runs if r.labels is not None}


def b0_paired_rubric(
    candidates: Sequence[SliceCandidate],
    runs_by_id: Mapping[str, Run],
    rule: AlertRule | None = None,
) -> list[SliceResult]:
    """Run the alert rule on the hidden rubric scores instead of proxy scores."""
    return evaluate_slices(candidates, rubric_scores(list(runs_by_id.values())), rule)


def b1_per_run_monitor(*args, **kwargs) -> list[SliceResult]:
    raise NotImplementedError("TODO: per-run LLM flag + alert on the flag rate of each slice")


def b2_metadata_only(*args, **kwargs) -> list[SliceResult]:
    raise NotImplementedError("TODO: compare run length, tool calls and tokens across slices")


def b3_bayesian_pooling(*args, **kwargs) -> list[SliceResult]:
    raise NotImplementedError(
        "TODO: per-slice credence update after each run, as in Wen et al. 2024"
    )
