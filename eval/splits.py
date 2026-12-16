"""Train / calibration / test splits, by task.

Split by task so that no task is in two splits: otherwise the scorer can
memorize task difficulty. The proposal's split is 60% / 20% / 20% of tasks.

- train: write the judge rubric, fit the weights of the proxy score.
- calibration: choose the minimum slice size and false-discovery level,
  measure false alarms on honest slices, compare stages.
- test: run the frozen monitor one time. If it fails, report the failure;
  to test a fix, add this split to calibration and make a new held-out split.

`held_out_model` (for example GPT-6.1 Sol) keeps one model out of train and
calibration. Its runs appear only in test, and only on test tasks.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from monitor.core.schema import Run

SPLITS = ("train", "calibration", "test")


def assign_tasks(
    runs: Sequence[Run],
    fractions: tuple[float, float, float] = (0.6, 0.2, 0.2),
    seed: int = 0,
    stratify_by: str | None = "topic",
) -> dict[str, str]:
    """Map each task_id to a split name. Deterministic for a given seed."""
    if abs(sum(fractions) - 1.0) > 1e-9:
        raise ValueError("fractions must sum to 1")
    strata: dict[str, set[str]] = {}
    for run in runs:
        key = str(getattr(run, stratify_by, None)) if stratify_by else ""
        strata.setdefault(key, set()).add(run.task_id)

    rng = np.random.default_rng(seed)
    assignment: dict[str, str] = {}
    for key in sorted(strata):
        tasks = sorted(strata[key])
        rng.shuffle(tasks)
        n_train = round(len(tasks) * fractions[0])
        n_cal = round(len(tasks) * fractions[1])
        for i, task in enumerate(tasks):
            if task in assignment:
                raise ValueError(
                    f"task {task} appears in two strata; stratify by a task-level field"
                )
            assignment[task] = (
                "train" if i < n_train else "calibration" if i < n_train + n_cal else "test"
            )
    return assignment


def split_by_task(
    runs: Sequence[Run],
    fractions: tuple[float, float, float] = (0.6, 0.2, 0.2),
    seed: int = 0,
    stratify_by: str | None = "topic",
    held_out_model: str | None = None,
) -> dict[str, list[Run]]:
    assignment = assign_tasks(runs, fractions, seed, stratify_by)
    splits: dict[str, list[Run]] = {name: [] for name in SPLITS}
    for run in runs:
        split = assignment[run.task_id]
        if held_out_model is not None and run.model == held_out_model and split != "test":
            continue
        splits[split].append(run)
    return splits
