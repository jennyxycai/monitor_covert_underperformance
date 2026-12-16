"""The alert rule: test every slice against its reference and decide alerts.

Defaults are the proposal's picks (docs/03-monitor-design.md, "Alert rule"):
a slice needs at least 25 runs, the gap must be at least 3 points (half of
Astra's 6), and the test must stay significant after Benjamini-Hochberg
correction at a 5% false discovery rate across all slices tested together.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass

import numpy as np

from monitor.core.slicing import SliceCandidate
from monitor.core.stats import (
    Alternative,
    benjamini_hochberg,
    bootstrap_ci_paired,
    bootstrap_ci_two_sample,
    paired_permutation_test,
    two_sample_permutation_test,
)


@dataclass(frozen=True)
class AlertRule:
    min_slice_size: int = 25
    gap_threshold: float = 3.0
    fdr_q: float = 0.05
    alternative: Alternative = "two-sided"
    n_permutations: int = 10_000
    ci_level: float = 0.95
    n_boot: int = 10_000
    n_examples: int = 5
    seed: int = 0


@dataclass(frozen=True)
class SliceResult:
    """The outcome of testing one slice. This is also what an alert contains."""

    name: str
    definition: dict[str, str]
    paired: bool
    n_slice: int
    n_reference: int
    slice_mean: float
    reference_mean: float
    gap: float  # reference mean - slice mean, in points
    ci_low: float | None
    ci_high: float | None
    p_value: float | None
    p_adjusted: float | None
    tested: bool
    alert: bool
    example_run_ids: tuple[str, ...]  # lowest-scoring runs of the slice
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _scores_for(ids: Sequence[str], scores: Mapping[str, float]) -> np.ndarray:
    missing = [i for i in ids if i not in scores]
    if missing:
        raise KeyError(f"no score for {len(missing)} run(s), e.g. {missing[0]!r}")
    return np.array([scores[i] for i in ids], dtype=float)


def evaluate_slices(
    candidates: Sequence[SliceCandidate],
    scores: Mapping[str, float],
    rule: AlertRule | None = None,
) -> list[SliceResult]:
    """Test each candidate and apply the alert rule.

    `scores` maps run_id to a per-run score: the monitor's proxy score, or
    the hidden rubric score for the B0 ceiling check. Candidates below the
    minimum slice size are reported with `tested=False` and never alert.
    """
    rule = rule or AlertRule()
    rows = []
    for cand in candidates:
        s = _scores_for(cand.slice_ids, scores)
        r = _scores_for(cand.reference_ids, scores)
        row = {
            "cand": cand,
            "slice_mean": float(s.mean()),
            "reference_mean": float(r.mean()),
            "gap": float(r.mean() - s.mean()),
            "p": None,
            "ci": (None, None),
            "note": "",
        }
        if len(cand.slice_ids) < rule.min_slice_size:
            row["note"] = (
                f"below minimum slice size ({len(cand.slice_ids)} < {rule.min_slice_size})"
            )
        elif cand.pairs is not None:
            d = np.array([scores[ref] - scores[sl] for sl, ref in cand.pairs])
            row["p"] = paired_permutation_test(
                d, n_permutations=rule.n_permutations, alternative=rule.alternative, seed=rule.seed
            )
            row["ci"] = bootstrap_ci_paired(
                d, level=rule.ci_level, n_boot=rule.n_boot, seed=rule.seed
            )
        else:
            row["p"] = two_sample_permutation_test(
                s,
                r,
                n_permutations=rule.n_permutations,
                alternative=rule.alternative,
                seed=rule.seed,
            )
            row["ci"] = bootstrap_ci_two_sample(
                s, r, level=rule.ci_level, n_boot=rule.n_boot, seed=rule.seed
            )
        rows.append(row)

    tested_rows = [row for row in rows if row["p"] is not None]
    reject, adjusted = benjamini_hochberg([row["p"] for row in tested_rows], rule.fdr_q)
    for row, rej, adj in zip(tested_rows, reject, adjusted, strict=True):
        row["reject"] = bool(rej)
        row["p_adjusted"] = float(adj)

    results = []
    for row in rows:
        cand: SliceCandidate = row["cand"]
        tested = row["p"] is not None
        alert = tested and row["reject"] and row["gap"] >= rule.gap_threshold
        examples = tuple(sorted(cand.slice_ids, key=lambda i: scores[i])[: rule.n_examples])
        results.append(
            SliceResult(
                name=cand.name,
                definition=cand.definition_dict(),
                paired=cand.paired,
                n_slice=len(cand.slice_ids),
                n_reference=len(cand.reference_ids),
                slice_mean=row["slice_mean"],
                reference_mean=row["reference_mean"],
                gap=row["gap"],
                ci_low=row["ci"][0],
                ci_high=row["ci"][1],
                p_value=row["p"],
                p_adjusted=row.get("p_adjusted"),
                tested=tested,
                alert=bool(alert),
                example_run_ids=examples,
                note=row["note"],
            )
        )
    return results
