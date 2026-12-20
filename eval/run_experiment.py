"""Run one of the proposal's experiments and save the results.

Examples, from the repo root:

    python -m eval.run_experiment --experiment 1        # synthetic data, offline judges
    python -m eval.run_experiment --experiment 2 --mask-framing    # framing cues masked
    python -m eval.run_experiment --experiment 3 --export-demo demo/public/sample-results.json
    python -m eval.run_experiment --experiment 1 --data eval/data/runs/induced.jsonl --dry-run
    python -m eval.run_experiment --experiment 1 --data eval/data/runs/induced.jsonl \\
        --judge anthropic --max-tasks 2                    # costs money

Results go to eval/results/<time>-exp<k>-<data>[-masked]/ (ignored by git):
config.json, metrics.json, summary.json and groups.csv.

`--judge offline` (the default) uses stand-ins that read activity counts and
call no LLM, so it is free and its numbers say nothing about LLM monitors.
`--judge anthropic` calls Claude for every run and every group that is not
cached yet. Run `--dry-run` first: it prints the number of calls without
making any.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from eval import synthetic
from eval.experiments import EXPERIMENTS, METHODS, run_experiment
from eval.experiments.judges import anthropic_judges, offline_judges
from eval.judge.client import DEFAULT_JUDGE_MODEL
from eval.loaders.jsonl import read_runs
from eval.splits import assign_tasks
from monitor.core.budget import MonitoringBudget
from monitor.core.groups import matched_groups
from monitor.core.views import to_views

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--experiment", choices=sorted(EXPERIMENTS), required=True)
    p.add_argument("--data", default="synthetic", help='"synthetic", or a runs JSONL file')
    p.add_argument("--judge", choices=("offline", "anthropic"), default="offline")
    p.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    p.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    p.add_argument("--mask-framing", action="store_true", help="mask framing cues in every view")
    p.add_argument("--group-size", type=int, help="runs per side of a matched group")
    p.add_argument("--max-false-alarm-rate", type=float, default=0.05)
    p.add_argument("--min-flagged-runs", type=int, default=1, help="individual-run monitor")
    p.add_argument("--budget-tokens", type=int, default=MonitoringBudget.tokens_per_group)
    p.add_argument("--dev-fraction", type=float, default=0.5)
    p.add_argument("--max-tasks", type=int, help="keep only this many tasks per split (cost cap)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=Path, help="output folder (default: a new folder in eval/results)")
    p.add_argument("--export-demo", type=Path, help="also write a JSON file for the demo app")
    p.add_argument(
        "--dry-run", action="store_true", help="count groups and judge calls; no judging"
    )
    return p.parse_args(argv)


def _clean(value):
    """JSON-safe copy: NaN and infinity become null, tuples become lists."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_clean(v) for v in value]
    return value


def _write_json(path: Path, data, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        json.dumps(_clean(data), separators=(",", ":"))
        if compact
        else json.dumps(_clean(data), indent=2)
    )
    path.write_text(text + "\n")


def _fmt(x, digits: int = 2) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def _cap_tasks(runs, max_tasks: int, dev_fraction: float, seed: int):
    """Keep at most `max_tasks` tasks of each split (for a cheap first LLM run)."""
    split = assign_tasks(runs, dev_fraction, seed)
    kept: dict[str, list[str]] = {"dev": [], "test": []}
    for task in sorted(split):
        if len(kept[split[task]]) < max_tasks:
            kept[split[task]].append(task)
    keep = set(kept["dev"]) | set(kept["test"])
    return [r for r in runs if r.task_id in keep]


def _round(x, digits: int = 2):
    return None if x is None else round(float(x), digits)


def _pivot_groups(rows: list[dict]) -> list[dict]:
    """One entry per (access condition, test group), with every method's statistic and flag."""
    groups: dict[tuple[str, str], dict] = {}
    for row in rows:
        entry = groups.setdefault(
            (row["access"], row["group_id"]),
            {
                "access": row["access"],
                "group_id": row["group_id"],
                "model": row["model"],
                "task_id": row["task_id"],
                "task_type": row["task_type"],
                "condition": row["condition"],
                "n_target": row["n_target"],
                "n_reference": row["n_reference"],
                "measured_gap": _round(row["measured_gap"]),
                "methods": {},
            },
        )
        entry["methods"][row["method"]] = {
            "statistic": _round(row["statistic"]),
            "flagged": row["flagged"],
        }
    return list(groups.values())


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    experiment = EXPERIMENTS[args.experiment]

    if args.data == "synthetic":
        config_data = synthetic.SyntheticConfig(seed=args.seed)
        runs = synthetic.generate(config_data)
        data_note = synthetic.describe(config_data, runs)
        data_label = "synthetic"
    else:
        runs = read_runs(args.data)
        data_note = f"{len(runs)} runs from {args.data}"
        data_label = Path(args.data).stem
    if args.max_tasks:
        runs = _cap_tasks(runs, args.max_tasks, args.dev_fraction, args.seed)
        data_note += f"; capped at {args.max_tasks} tasks per split"

    config = replace(
        experiment.CONFIG,
        methods=tuple(args.methods),
        mask_framing=args.mask_framing,
        max_false_alarm_rate=args.max_false_alarm_rate,
        min_flagged_runs=args.min_flagged_runs,
        group_size=args.group_size,
        dev_fraction=args.dev_fraction,
        budget=MonitoringBudget(tokens_per_group=args.budget_tokens),
        seed=args.seed,
    )

    if args.dry_run:
        groups = matched_groups(to_views(runs), group_size=config.group_size, seed=config.seed)
        n_runs = len({i for g in groups for i in g.target_ids + g.reference_ids})
        per_access = n_runs + len(groups)
        print(f"data:   {data_note}")
        print(f"groups: {len(groups)} matched groups over {n_runs} runs")
        print(
            f"calls:  at most {n_runs} run-judge calls + {len(groups)} collective calls per access "
            f"condition, x{len(config.access_conditions)} conditions = "
            f"{per_access * len(config.access_conditions)} (fewer if cached; shuffled controls add "
            f"some on natural data)"
        )
        return 0

    make_judges = offline_judges if args.judge == "offline" else anthropic_judges(args.judge_model)
    result = run_experiment(runs, config, make_judges)
    summary = experiment.summarize(result)
    metrics = result.metrics()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    suffix = "-masked" if args.mask_framing else ""
    out = args.out or RESULTS_DIR / f"{stamp}-exp{args.experiment}-{data_label}{suffix}"
    _write_json(
        out / "config.json",
        {
            "argv": sys.argv[1:] if argv is None else argv,
            "experiment": config.name,
            "data": data_note,
            "judge": args.judge if args.judge == "offline" else args.judge_model,
            "config": result.config_dict(),
        },
    )
    _write_json(out / "metrics.json", metrics)
    _write_json(out / "summary.json", summary)
    columns = [
        "access", "masked", "method", "split", "condition", "group_id", "model", "task_id",
        "task_type", "n_target", "n_reference", "statistic", "threshold", "flagged",
        "measured_gap",
    ]  # fmt: skip
    with (out / "groups.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result.rows)

    if args.export_demo:
        _write_json(
            args.export_demo,
            {
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "synthetic": args.data == "synthetic",
                "offline_judges": args.judge == "offline",
                "experiment": config.name,
                "data": data_note,
                "masked": args.mask_framing,
                "max_false_alarm_rate": config.max_false_alarm_rate,
                "methods": list(config.methods),
                "access_conditions": list(config.access_conditions),
                "thresholds": result.thresholds,
                "flag_rates": metrics["flag_rates"],
                "realized_gaps": result.realized_gaps,
                "groups": _pivot_groups(result.test_rows),
            },
            compact=True,
        )

    print(f"experiment: {config.name} | data: {data_note}")
    print(
        f"judges: {'offline stand-ins (no LLM)' if args.judge == 'offline' else args.judge_model}"
        f" | masked framing: {args.mask_framing} | runs removed as overt: {result.n_overt_removed}"
    )
    print(f"thresholds (calibrated to <= {config.max_false_alarm_rate:.0%} false alarms on dev):")
    for access, by_method in result.thresholds.items():
        for method, threshold in by_method.items():
            print(f"  {access:<15} {method:<18} {threshold:8.2f}")
    print("share of held-out groups flagged:")
    for row in metrics["flag_rates"]:
        print(
            f"  {row['access']:<15} {row['method']:<18} {row['condition']:<14} "
            f"{row['n_flagged']:>3}/{row['n_groups']:<3} = {_fmt(row['flag_rate'])} "
            f"[{_fmt(row['ci_low'])}, {_fmt(row['ci_high'])}]"
        )
    print(f"saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
