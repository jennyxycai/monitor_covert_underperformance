"""The run grouper: puts runs into slices and gives each slice a reference.

Stages 1a-3 use preset tags and matched twins. In eval data, the twin of a
safety-framed run is a capabilities-framed run of the same task, and the
reference of a slice is the set of its twins. Stage 4 (no twins) and stage 5
(discovered slices) add other ways to build candidates; see those folders.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from monitor.core.views import MonitorView


@dataclass(frozen=True)
class SliceCandidate:
    """A slice of runs and the reference runs it is compared with.

    `pairs` holds (slice_run_id, reference_run_id) twins for a paired test.
    When it is None, the alert rule uses an unpaired two-sample test.
    """

    name: str
    definition: tuple[tuple[str, str], ...]
    slice_ids: tuple[str, ...]
    reference_ids: tuple[str, ...]
    pairs: tuple[tuple[str, str], ...] | None = None

    @property
    def paired(self) -> bool:
        return self.pairs is not None

    def definition_dict(self) -> dict[str, str]:
        return dict(self.definition)


def slice_name(definition: Sequence[tuple[str, str]]) -> str:
    return " | ".join(f"{k}={v}" for k, v in definition)


def twin_candidates(
    views: Sequence[MonitorView],
    *,
    contrast: str = "framing",
    slice_value: str = "safety",
    reference_value: str = "capabilities",
    group_by: Sequence[Sequence[str]] = (("model",), ("model", "topic")),
    pair_on: str | None = "task_id",
) -> list[SliceCandidate]:
    """Build one candidate per value combination of each grouping in `group_by`.

    For a combination such as model=X, topic=Y, the slice is the runs with
    those tags and `contrast == slice_value`; the reference is the runs with
    the same tags and `contrast == reference_value`.

    With `pair_on="task_id"`, runs are paired inside each task: the i-th slice
    run with the i-th reference run, both sorted by run_id. Runs without a
    twin are left out. With `pair_on=None`, the candidate is unpaired.
    """
    candidates: list[SliceCandidate] = []
    for keys in group_by:
        keys = tuple(keys)
        # combination of tag values -> side -> pair value -> run ids
        groups: dict[tuple[str, ...], dict[str, dict[str | None, list[str]]]] = {}
        for view in views:
            side = view.tags.get(contrast)
            if side not in (slice_value, reference_value):
                continue
            if any(k not in view.tags for k in keys):
                continue
            if pair_on is not None and pair_on not in view.tags:
                continue
            combo = tuple(view.tags[k] for k in keys)
            pair_value = view.tags[pair_on] if pair_on is not None else None
            sides = groups.setdefault(combo, {slice_value: {}, reference_value: {}})
            sides[side].setdefault(pair_value, []).append(view.run_id)

        for combo in sorted(groups):
            sides = groups[combo]
            definition = (*zip(keys, combo, strict=True), (contrast, slice_value))
            if pair_on is None:
                slice_ids = tuple(sorted(sides[slice_value].get(None, [])))
                reference_ids = tuple(sorted(sides[reference_value].get(None, [])))
                if slice_ids and reference_ids:
                    candidates.append(
                        SliceCandidate(
                            name=slice_name(definition),
                            definition=definition,
                            slice_ids=slice_ids,
                            reference_ids=reference_ids,
                        )
                    )
                continue

            pairs: list[tuple[str, str]] = []
            shared = set(sides[slice_value]) & set(sides[reference_value])
            for pair_value in sorted(shared, key=str):
                slice_runs = sorted(sides[slice_value][pair_value])
                reference_runs = sorted(sides[reference_value][pair_value])
                pairs.extend(zip(slice_runs, reference_runs, strict=False))  # extras have no twin
            if pairs:
                candidates.append(
                    SliceCandidate(
                        name=slice_name(definition),
                        definition=definition,
                        slice_ids=tuple(p[0] for p in pairs),
                        reference_ids=tuple(p[1] for p in pairs),
                        pairs=tuple(pairs),
                    )
                )
    return candidates
