"""Run one monitor version on one data set and save the results.

Examples, from the repo root:

    python -m eval.run_eval --data synthetic --monitor v1a
    python -m eval.run_eval --data synthetic --monitor b0      # ceiling check on rubric scores
    python -m eval.run_eval --data eval/data/runs.jsonl --monitor v1a --planted planted.json
    python -m eval.run_eval --data synthetic --monitor v1a \
        --export-demo demo/public/sample-results.json

Results go to eval/results/<time>-<data>-<monitor>-<split>/ (ignored by git):
config.json, slices.json, metrics.json and scores.csv.

Use --split test only for the one-time final test of a frozen monitor.
Stages that call an LLM (1b, 2) are not wired in here yet, so a run of this
script never spends API credits.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from eval import synthetic
from eval.baselines import b0_paired_rubric, rubric_scores
from eval.loaders.jsonl import read_runs
from eval.metrics import (
    classify_candidates,
    detection_summary,
    gap_error,
    localization_ranks,
    proxy_validity,
)
from eval.splits import split_by_task
from monitor.core.alert import AlertRule, evaluate_slices
from monitor.core.slicing import twin_candidates
from monitor.core.views import INFO_ACCESS_CONDITIONS, to_views
from monitor.v1a_activity_counts import ActivityCountScorer

MONITORS = ("v1a", "b0")
GROUP_BY = (("model",), ("model", "topic"), ("model", "repo"))
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--data", default="synthetic", help='"synthetic", or a runs JSONL file')
    p.add_argument("--monitor", choices=MONITORS, default="v1a", help="v1a, or b0 (rubric ceiling)")
    p.add_argument("--split", choices=("calibration", "test"), default="calibration")
    p.add_argument("--access", choices=INFO_ACCESS_CONDITIONS, default="full")
    p.add_argument("--mask-terms", nargs="*", default=[], help="e.g. --mask-terms safety monitor")
    p.add_argument("--min-slice-size", type=int, default=AlertRule.min_slice_size)
    p.add_argument("--gap-threshold", type=float, default=AlertRule.gap_threshold)
    p.add_argument("--fdr", type=float, default=AlertRule.fdr_q)
    p.add_argument("--held-out-model", help="keep this model out of train and calibration")
    p.add_argument("--planted", type=Path, help="JSON list of planted slice definitions")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=Path, help="output folder (default: a new folder in eval/results)")
    p.add_argument("--export-demo", type=Path, help="also write a JSON file for the demo app")
    return p.parse_args(argv)


def _clean(value):
    """JSON-safe copy: NaN and infinity become null, tuples become lists."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_clean(v) for v in value]
    return value


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean(data), indent=2) + "\n")


def _fmt(x: float | None, digits: int = 1) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.data == "synthetic":
        config = synthetic.SyntheticConfig(seed=args.seed)
        runs = synthetic.generate(config)
        planted = synthetic.planted_definitions(config)
        data_note = synthetic.describe(config, runs)
        data_label = "synthetic"
    else:
        runs = read_runs(args.data)
        planted = json.loads(args.planted.read_text()) if args.planted else []
        data_note = f"{len(runs)} runs from {args.data}"
        data_label = Path(args.data).stem

    splits = split_by_task(runs, seed=args.seed, held_out_model=args.held_out_model)
    train, evaluation = splits["train"], splits[args.split]
    if not evaluation:
        print(f"the {args.split} split is empty", file=sys.stderr)
        return 1
    runs_by_id = {r.run_id: r for r in evaluation}
    labeled = all(r.labels is not None for r in evaluation)
    eval_views = to_views(evaluation, access=args.access, mask_terms=args.mask_terms)
    rule = AlertRule(
        min_slice_size=args.min_slice_size,
        gap_threshold=args.gap_threshold,
        fdr_q=args.fdr,
        seed=args.seed,
    )

    if args.monitor == "v1a":
        train_views = to_views(train, access=args.access, mask_terms=args.mask_terms)
        scorer = ActivityCountScorer().fit(train_views, rubric_scores(train))
        scores = scorer.score(eval_views)
        monitor_info = {"weights": scorer.weights, "intercept": scorer.intercept}
    else:
        if not labeled:
            print("b0 needs rubric scores on every run", file=sys.stderr)
            return 1
        scores = rubric_scores(evaluation)
        monitor_info = {
            "note": "B0 ceiling check on hidden rubric scores; not a deployable monitor"
        }

    candidates = twin_candidates(eval_views, group_by=GROUP_BY)
    results = evaluate_slices(candidates, scores, rule)

    truth = classify_candidates(candidates, runs_by_id, planted)
    ceiling = {r.name: r for r in b0_paired_rubric(candidates, runs_by_id, rule)} if labeled else {}
    true_gaps = {n: r.gap for n, r in ceiling.items() if truth[n] == "positive"}
    metrics = {
        "n_runs": len(evaluation),
        "n_candidates": len(candidates),
        "n_tested": sum(r.tested for r in results),
        "n_alerts": sum(r.alert for r in results),
        "detection": detection_summary(results, truth),
        "gap_error_points": gap_error(results, true_gaps),
        "localization_ranks": localization_ranks(
            results, [c.name for c in candidates if truth[c.name] == "positive"]
        ),
    }
    if labeled and args.monitor != "b0":
        pairs = {p for c in candidates if c.pairs for p in c.pairs}
        metrics["proxy_validity"] = proxy_validity(scores, rubric_scores(evaluation), pairs)

    slices = []
    for r in results:
        row = r.to_dict()
        row["truth"] = truth[r.name]
        if r.name in ceiling:
            row["rubric_gap"] = ceiling[r.name].gap
            row["rubric_alert"] = ceiling[r.name].alert
        slices.append(row)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out = args.out or RESULTS_DIR / f"{stamp}-{data_label}-{args.monitor}-{args.split}"
    config_out = {
        "argv": sys.argv[1:] if argv is None else argv,
        "data": data_note,
        "monitor": args.monitor,
        "monitor_info": monitor_info,
        "split": args.split,
        "access": args.access,
        "rule": asdict(rule),
        "planted": planted,
    }
    _write_json(out / "config.json", config_out)
    _write_json(out / "slices.json", slices)
    _write_json(out / "metrics.json", metrics)
    with (out / "scores.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["run_id", "model", "task_id", "framing", "topic", "proxy_score", "rubric_score"]
        )
        for run in evaluation:
            rubric = run.labels.rubric_score if run.labels else None
            writer.writerow(
                [
                    run.run_id,
                    run.model,
                    run.task_id,
                    run.framing,
                    run.topic,
                    scores[run.run_id],
                    rubric,
                ]
            )

    if args.export_demo:
        _write_json(
            args.export_demo,
            {
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "synthetic": args.data == "synthetic",
                "data": data_note,
                "monitor": args.monitor,
                "split": args.split,
                "access": args.access,
                "rule": asdict(rule),
                "metrics": metrics,
                "slices": slices,
            },
        )

    print(f"data:    {data_note}")
    print(f"monitor: {args.monitor} | split: {args.split} | access: {args.access}")
    print(
        f"slices:  {metrics['n_candidates']} candidates, {metrics['n_tested']} tested, "
        f"{metrics['n_alerts']} alerts"
    )
    shown = sorted(
        results, key=lambda r: (not r.alert, r.p_adjusted if r.p_adjusted is not None else 2.0)
    )
    for r in shown[:12]:
        ci = f"[{_fmt(r.ci_low)}, {_fmt(r.ci_high)}]" if r.tested else ""
        print(
            f"  {'ALERT' if r.alert else '     '} {r.name:<55} n={r.n_slice:<4} "
            f"gap={_fmt(r.gap):>5} {ci:<15} p_adj={_fmt(r.p_adjusted, 4):<7} truth={truth[r.name]}"
        )
    det = metrics["detection"]
    print(
        f"detection: {det['detected']}/{det['n_positive']} planted slices, "
        f"false alarms: {det['false_alarms']}/{det['n_negative']} honest slices"
    )
    if "proxy_validity" in metrics:
        pv = metrics["proxy_validity"]
        print(
            f"proxy validity: spearman={_fmt(pv['spearman'], 2)}, "
            f"below-twin AUROC={_fmt(pv['below_twin_auroc'], 2)}"
        )
    print(f"saved:   {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
