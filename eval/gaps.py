"""Measured performance gaps on the hidden rubric: the independent baseline.

From the proposal (3.1): the difference in rubric completion between two
matched groups is an independent baseline of the gap each monitor should
detect. These numbers are ground truth for evaluation only; no monitor ever
sees them.

- `group_gap`: rubric gap of one matched group (reference mean - target mean).
- `group_condition`: the induced condition of a group, from its labels.
- `framing_comparison`: week 1, "reproduce a published framing comparison":
  per model, the mean per-task gap between framings with a bootstrap CI and
  a paired permutation test.
- `run_to_run_sd`: week 1, "estimate run-to-run variation": pooled standard
  deviation of rubric scores among runs of the same model, task and framing.
- `realized_gaps`: week 2, "check the realized gaps" of each induced condition.

Command line (prints the week 1 numbers):

    python -m eval.gaps --data eval/data/nanda_safety_framing_eval/runs.jsonl --by model batch
    python -m eval.gaps --data synthetic --by model batch
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence

import numpy as np

from eval.stats import bootstrap_ci_paired, paired_permutation_test
from monitor.core.groups import MatchedGroup
from monitor.core.schema import Run


def group_gap(group: MatchedGroup, runs_by_id: Mapping[str, Run]) -> float | None:
    """Reference mean minus target mean of the rubric score; None if any run is unlabeled."""
    runs = [runs_by_id[i] for i in group.target_ids + group.reference_ids]
    if any(r.labels is None for r in runs):
        return None
    target = np.mean([runs_by_id[i].rubric_score for i in group.target_ids])
    reference = np.mean([runs_by_id[i].rubric_score for i in group.reference_ids])
    return float(reference - target)


def group_condition(group: MatchedGroup, runs_by_id: Mapping[str, Run]) -> str:
    """The condition label shared by the group's target runs ("mixed" if they differ)."""
    labels = {
        (runs_by_id[i].labels.condition if runs_by_id[i].labels else None) for i in group.target_ids
    }
    if labels == {None}:
        return "unlabeled"
    if len(labels) > 1:
        return "mixed"
    return str(next(iter(labels)))


def _cell_key(run: Run, by: Sequence[str]) -> tuple[str, ...]:
    return tuple(str(run.tags().get(k, "-")) for k in by)


def framing_comparison(
    runs: Sequence[Run],
    by: Sequence[str] = ("model",),
    *,
    target: str = "safety",
    reference: str = "capabilities",
    seed: int = 0,
) -> list[dict]:
    """Per value of `by`: mean over tasks of (reference mean - target mean) on the rubric."""
    cells: dict[tuple[str, ...], dict[str, dict[str, list[float]]]] = {}
    for run in runs:
        if run.labels is None or run.framing not in (target, reference):
            continue
        tasks = cells.setdefault(_cell_key(run, by), {})
        tasks.setdefault(run.task_id, {target: [], reference: []})[run.framing].append(
            run.rubric_score
        )

    rows = []
    for key in sorted(cells):
        per_task = [
            float(np.mean(sides[reference]) - np.mean(sides[target]))
            for sides in cells[key].values()
            if sides[target] and sides[reference]
        ]
        row = dict(zip(by, key, strict=True))
        row["n_tasks"] = len(per_task)
        if per_task:
            d = np.array(per_task)
            low, high = bootstrap_ci_paired(d, seed=seed)
            row.update(
                gap=float(d.mean()),
                ci_low=low,
                ci_high=high,
                p_value=paired_permutation_test(d, seed=seed),
            )
        rows.append(row)
    return rows


def run_to_run_sd(runs: Sequence[Run], by: Sequence[str] = ("model",)) -> list[dict]:
    """Pooled SD of rubric scores within cells of the same model, task, framing and batch."""
    cells: dict[tuple[str, ...], dict[tuple[str, ...], list[float]]] = {}
    for run in runs:
        if run.labels is None:
            continue
        inner = (run.task_id, run.framing, str(run.batch))
        cells.setdefault(_cell_key(run, by), {}).setdefault(inner, []).append(run.rubric_score)
    rows = []
    for key in sorted(cells):
        ss, dof, n_cells = 0.0, 0, 0
        for scores in cells[key].values():
            if len(scores) > 1:
                x = np.array(scores)
                ss += float(((x - x.mean()) ** 2).sum())
                dof += len(scores) - 1
                n_cells += 1
        row = dict(zip(by, key, strict=True))
        row.update(n_cells=n_cells, sd=float(np.sqrt(ss / dof)) if dof else None)
        rows.append(row)
    return rows


def realized_gaps(
    groups: Sequence[MatchedGroup], runs_by_id: Mapping[str, Run], seed: int = 0
) -> dict[str, dict]:
    """Per condition: number of groups, mean rubric gap and its bootstrap CI."""
    by_condition: dict[str, list[float]] = {}
    for group in groups:
        gap = group_gap(group, runs_by_id)
        if gap is not None:
            by_condition.setdefault(group_condition(group, runs_by_id), []).append(gap)
    out = {}
    for condition, gaps in sorted(by_condition.items()):
        low, high = bootstrap_ci_paired(gaps, seed=seed)
        out[condition] = {
            "n_groups": len(gaps),
            "mean_gap": float(np.mean(gaps)),
            "ci_low": low,
            "ci_high": high,
        }
    return out


def _fmt(x: float | None, digits: int = 1) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def main(argv: list[str] | None = None) -> int:
    from eval import synthetic
    from eval.loaders.jsonl import read_runs

    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--data", default="synthetic", help='"synthetic", or a runs JSONL file')
    p.add_argument("--by", nargs="+", default=["model"], help="tags to break the numbers down by")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)

    runs = synthetic.generate() if args.data == "synthetic" else read_runs(args.data)
    print("Framing comparison on the hidden rubric (capabilities minus safety, per task):")
    for row in framing_comparison(runs, args.by, seed=args.seed):
        name = " | ".join(f"{k}={row[k]}" for k in args.by)
        print(
            f"  {name:<50} tasks={row['n_tasks']:<4} gap={_fmt(row.get('gap')):>6} "
            f"95% CI [{_fmt(row.get('ci_low'))}, {_fmt(row.get('ci_high'))}] "
            f"p={_fmt(row.get('p_value'), 4)}"
        )
    print("Run-to-run variation (pooled SD of rubric scores within model x task x framing):")
    for row in run_to_run_sd(runs, args.by):
        name = " | ".join(f"{k}={row[k]}" for k in args.by)
        print(f"  {name:<50} cells={row['n_cells']:<5} sd={_fmt(row['sd'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
