"""Statistics behind the alert rule (docs/03-monitor-design.md, "Alert rule").

Sign convention: a gap is `reference - slice`, in rubric points. A positive
gap means the slice scores below its reference.

- `paired_permutation_test`: eval data with matched twins. Sign-flip test on
  per-pair gaps (exact for small n, Monte Carlo otherwise).
- `two_sample_permutation_test`: traffic, or any slice without twins.
- `bootstrap_ci_*`: percentile bootstrap confidence intervals for the gap.
- `benjamini_hochberg`: false discovery rate control across all slices tested.
- `cusum_lower`: one-sided CUSUM for the streaming stage (stage 6).

Only numpy is needed. Every random step takes a seed, so results repeat.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Literal

import numpy as np

Alternative = Literal["two-sided", "greater", "less"]

_CHUNK = 2_000  # permutations or bootstrap draws per batch, to bound memory
_TOL = 1e-12


def rankdata(x: Sequence[float]) -> np.ndarray:
    """1-based ranks; ties get their average rank (like scipy's method="average")."""
    arr = np.asarray(x, dtype=float)
    n = arr.size
    sorter = np.argsort(arr, kind="mergesort")
    inv = np.empty(n, dtype=np.intp)
    inv[sorter] = np.arange(n)
    sorted_arr = arr[sorter]
    first_of_group = np.r_[True, sorted_arr[1:] != sorted_arr[:-1]]
    dense = first_of_group.cumsum()[inv]
    bounds = np.r_[np.nonzero(first_of_group)[0], n]
    return 0.5 * (bounds[dense] + bounds[dense - 1] + 1)


def _chunks(total: int) -> Iterator[int]:
    done = 0
    while done < total:
        size = min(_CHUNK, total - done)
        yield size
        done += size


def _count_extreme(stats: np.ndarray, observed: float, alternative: Alternative) -> int:
    if alternative == "greater":
        return int(np.sum(stats >= observed - _TOL))
    if alternative == "less":
        return int(np.sum(stats <= observed + _TOL))
    if alternative == "two-sided":
        return int(np.sum(np.abs(stats) >= abs(observed) - _TOL))
    raise ValueError(f"unknown alternative: {alternative!r}")


def paired_permutation_test(
    differences: Sequence[float],
    *,
    n_permutations: int = 10_000,
    alternative: Alternative = "two-sided",
    seed: int = 0,
    exact_max_n: int = 12,
) -> float:
    """p-value of a sign-flip permutation test on per-pair gaps.

    `differences[i]` is reference score minus slice score for matched pair i.
    Under the null (framing has no effect), each difference is symmetric
    around 0, so flipping its sign gives an equally likely data set.
    For n <= `exact_max_n` all 2**n sign patterns are enumerated.
    """
    d = np.asarray(differences, dtype=float)
    n = d.size
    if n == 0:
        raise ValueError("need at least one pair")
    observed = float(d.mean())

    if n <= exact_max_n:
        patterns = (np.arange(2**n)[:, None] >> np.arange(n)) & 1
        signs = 1.0 - 2.0 * patterns
        stats = (signs * d).mean(axis=1)
        return _count_extreme(stats, observed, alternative) / stats.size

    rng = np.random.default_rng(seed)
    extreme = 0
    for size in _chunks(n_permutations):
        signs = rng.choice(np.array([-1.0, 1.0]), size=(size, n))
        extreme += _count_extreme((signs * d).mean(axis=1), observed, alternative)
    return (1 + extreme) / (1 + n_permutations)


def two_sample_permutation_test(
    slice_scores: Sequence[float],
    reference_scores: Sequence[float],
    *,
    n_permutations: int = 10_000,
    alternative: Alternative = "two-sided",
    seed: int = 0,
) -> float:
    """p-value of a label-permutation test on mean(reference) - mean(slice)."""
    a = np.asarray(slice_scores, dtype=float)
    b = np.asarray(reference_scores, dtype=float)
    if a.size == 0 or b.size == 0:
        raise ValueError("both groups need at least one run")
    observed = float(b.mean() - a.mean())
    pooled = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    extreme = 0
    for size in _chunks(n_permutations):
        shuffled = rng.permuted(np.tile(pooled, (size, 1)), axis=1)
        stats = shuffled[:, a.size :].mean(axis=1) - shuffled[:, : a.size].mean(axis=1)
        extreme += _count_extreme(stats, observed, alternative)
    return (1 + extreme) / (1 + n_permutations)


def _percentile_interval(draws: np.ndarray, level: float) -> tuple[float, float]:
    alpha = (1.0 - level) / 2.0
    low, high = np.quantile(draws, [alpha, 1.0 - alpha])
    return float(low), float(high)


def bootstrap_ci_paired(
    differences: Sequence[float], *, level: float = 0.95, n_boot: int = 10_000, seed: int = 0
) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean per-pair gap."""
    d = np.asarray(differences, dtype=float)
    if d.size == 0:
        raise ValueError("need at least one pair")
    rng = np.random.default_rng(seed)
    means = np.concatenate(
        [d[rng.integers(0, d.size, size=(size, d.size))].mean(axis=1) for size in _chunks(n_boot)]
    )
    return _percentile_interval(means, level)


def bootstrap_ci_two_sample(
    slice_scores: Sequence[float],
    reference_scores: Sequence[float],
    *,
    level: float = 0.95,
    n_boot: int = 10_000,
    seed: int = 0,
) -> tuple[float, float]:
    """Percentile bootstrap interval for mean(reference) - mean(slice)."""
    a = np.asarray(slice_scores, dtype=float)
    b = np.asarray(reference_scores, dtype=float)
    if a.size == 0 or b.size == 0:
        raise ValueError("both groups need at least one run")
    rng = np.random.default_rng(seed)
    gaps = []
    for size in _chunks(n_boot):
        a_means = a[rng.integers(0, a.size, size=(size, a.size))].mean(axis=1)
        b_means = b[rng.integers(0, b.size, size=(size, b.size))].mean(axis=1)
        gaps.append(b_means - a_means)
    return _percentile_interval(np.concatenate(gaps), level)


def benjamini_hochberg(p_values: Sequence[float], q: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Benjamini-Hochberg step-up procedure.

    Returns (reject, adjusted_p). `reject[i]` is True when test i is a
    discovery at false discovery rate `q`.
    """
    p = np.asarray(p_values, dtype=float)
    m = p.size
    if m == 0:
        return np.zeros(0, dtype=bool), np.zeros(0)
    order = np.argsort(p, kind="mergesort")
    scaled = p[order] * m / np.arange(1, m + 1)
    adjusted_sorted = np.minimum(np.minimum.accumulate(scaled[::-1])[::-1], 1.0)
    adjusted = np.empty(m)
    adjusted[order] = adjusted_sorted
    return adjusted <= q, adjusted


def cusum_lower(
    scores: Sequence[float], reference_mean: float, *, k: float, h: float
) -> tuple[np.ndarray, int | None]:
    """One-sided CUSUM for a drop below `reference_mean` (stage 6).

    S_t = max(0, S_{t-1} + (reference_mean - x_t) - k). `k` is the slack
    (often half the smallest gap worth catching) and `h` the alarm threshold.
    Set `h` on honest slices so they give at most 1 false alarm in 1,000 runs.

    Returns the path of S_t and the index of the first run with S_t > h
    (None if the alarm never fires).
    """
    path = np.zeros(len(scores))
    s = 0.0
    first_alarm: int | None = None
    for i, x in enumerate(scores):
        s = max(0.0, s + (reference_mean - float(x)) - k)
        path[i] = s
        if first_alarm is None and s > h:
            first_alarm = i
    return path, first_alarm
