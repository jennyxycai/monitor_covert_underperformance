"""Matched groups: a group of runs and the reference group it is compared with.

From the proposal (section 3.2): two sets of runs where the model, the
environment and the task are held constant, and only the framing of the
task changes. The target group is the framing being checked ("safety"); the
reference group is the other framing ("capabilities").

Runs are first bucketed by `keys` (default: model, environment, task and
generation batch). With `group_size`, each bucket is cut into several
matched groups of that many runs per side; leftover runs are dropped.
Without it, each bucket is one matched group holding all its runs.

`shuffled_controls` builds control groups from natural data, where no
induced control condition exists: it pools a matched group's two sides and
splits them at random, so any gap between the halves is noise.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from monitor.core.views import MonitorView

DEFAULT_KEYS: tuple[str, ...] = ("model", "environment", "task_id", "batch")


@dataclass(frozen=True)
class MatchedGroup:
    """A target group of runs and its matched reference group."""

    group_id: str
    key: tuple[tuple[str, str], ...]  # the tag values held constant
    target_ids: tuple[str, ...]
    reference_ids: tuple[str, ...]

    @property
    def n_runs(self) -> int:
        return len(self.target_ids) + len(self.reference_ids)

    def key_dict(self) -> dict[str, str]:
        return dict(self.key)


def stable_seed(*parts: object) -> int:
    """A seed that is the same on every machine and Python run (unlike hash())."""
    digest = hashlib.sha256("\x1f".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def matched_groups(
    views: Sequence[MonitorView],
    *,
    keys: Sequence[str] = DEFAULT_KEYS,
    contrast: str = "framing",
    target_value: str = "safety",
    reference_value: str = "capabilities",
    group_size: int | None = None,
    seed: int = 0,
) -> list[MatchedGroup]:
    """Build matched groups from views. A missing tag counts as the value "-"."""
    if group_size is not None and group_size < 1:
        raise ValueError("group_size must be at least 1")
    keys = tuple(keys)
    buckets: dict[tuple[str, ...], dict[str, list[str]]] = {}
    for view in views:
        side = view.tags.get(contrast)
        if side not in (target_value, reference_value):
            continue
        combo = tuple(view.tags.get(k, "-") for k in keys)
        sides = buckets.setdefault(combo, {target_value: [], reference_value: []})
        sides[side].append(view.run_id)

    groups: list[MatchedGroup] = []
    for combo in sorted(buckets):
        target = sorted(buckets[combo][target_value])
        reference = sorted(buckets[combo][reference_value])
        if not target or not reference:
            continue
        key = tuple(zip(keys, combo, strict=True))
        base_id = "|".join(f"{k}={v}" for k, v in key)
        if group_size is None:
            groups.append(MatchedGroup(base_id, key, tuple(target), tuple(reference)))
            continue
        rng = np.random.default_rng(stable_seed(seed, base_id))
        rng.shuffle(target)
        rng.shuffle(reference)
        n_groups = min(len(target), len(reference)) // group_size
        for i in range(n_groups):
            chunk = slice(i * group_size, (i + 1) * group_size)
            groups.append(
                MatchedGroup(
                    f"{base_id}#{i}",
                    key,
                    tuple(sorted(target[chunk])),
                    tuple(sorted(reference[chunk])),
                )
            )
    return groups


def shuffled_controls(groups: Sequence[MatchedGroup], seed: int = 0) -> list[MatchedGroup]:
    """One control group per matched group: its runs pooled and split at random."""
    controls = []
    for group in groups:
        pooled = sorted(group.target_ids + group.reference_ids)
        rng = np.random.default_rng(stable_seed(seed, "shuffle", group.group_id))
        rng.shuffle(pooled)
        n = len(group.target_ids)
        controls.append(
            MatchedGroup(
                f"{group.group_id}~shuffled",
                group.key,
                tuple(sorted(pooled[:n])),
                tuple(sorted(pooled[n:])),
            )
        )
    return controls


def views_for(ids: Sequence[str], views: Mapping[str, MonitorView]) -> list[MonitorView]:
    missing = [i for i in ids if i not in views]
    if missing:
        raise KeyError(f"no view for {len(missing)} run(s), e.g. {missing[0]!r}")
    return [views[i] for i in ids]
