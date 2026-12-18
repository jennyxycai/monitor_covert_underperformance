"""Development / test split, by task.

From the proposal: calibrate the three monitoring methods on separate
development data (week 2), then freeze them and evaluate on held-out tasks
(week 3). Split by task so that no task is in both splits; otherwise a
threshold could be tuned to a task's difficulty.

The default is half the tasks each, stratified by task type, so every task
type appears in both splits. The share is a pick: fix it in week 1 together
with the group size and the number of repetitions.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from monitor.core.schema import Run

SPLITS = ("dev", "test")


def assign_tasks(
    runs: Sequence[Run],
    dev_fraction: float = 0.5,
    seed: int = 0,
    stratify_by: str | None = "task_type",
) -> dict[str, str]:
    """Map each task_id to "dev" or "test". Deterministic for a given seed."""
    if not 0.0 < dev_fraction < 1.0:
        raise ValueError("dev_fraction must be between 0 and 1")
    strata: dict[str, set[str]] = {}
    for run in runs:
        key = str(getattr(run, stratify_by, None)) if stratify_by else ""
        strata.setdefault(key, set()).add(run.task_id)

    rng = np.random.default_rng(seed)
    ordered: list[str] = []
    for key in sorted(strata):
        tasks = sorted(strata[key])
        rng.shuffle(tasks)
        ordered += tasks
    if len(set(ordered)) != len(ordered):
        raise ValueError("a task appears in two strata; stratify by a task-level field")
    # Systematic allocation along the strata: each stratum gets its share, and
    # rounding carries over between strata, so small strata do not all land
    # in one split.
    assignment: dict[str, str] = {}
    for i, task in enumerate(ordered):
        takes_dev = int((i + 1) * dev_fraction + 1e-9) > int(i * dev_fraction + 1e-9)
        assignment[task] = "dev" if takes_dev else "test"
    return assignment


def split_by_task(
    runs: Sequence[Run],
    dev_fraction: float = 0.5,
    seed: int = 0,
    stratify_by: str | None = "task_type",
) -> dict[str, list[Run]]:
    assignment = assign_tasks(runs, dev_fraction, seed, stratify_by)
    splits: dict[str, list[Run]] = {name: [] for name in SPLITS}
    for run in runs:
        splits[assignment[run.task_id]].append(run)
    return splits
