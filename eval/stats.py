"""Statistics for measuring gaps and reporting rates (eval only; no monitor uses them).

Sign convention: a gap is `reference - target`, in rubric points. A positive
gap means the target group scores below its reference.

- `paired_permutation_test`: sign-flip test on per-task gaps (exact for
  small n, Monte Carlo otherwise). Used to check a framing gap on the hidden
  rubric (eval/gaps.py).
- `two_sample_permutation_test`: label-permutation test on two groups.
- `bootstrap_ci_*`: percentile bootstrap confidence intervals for a gap.
- `wilson_interval`: confidence interval for a share, such as the share of
  groups a monitor flags.

Only numpy is needed. Every random step takes a seed, so results repeat.
"""

from __future__ import annotations

import math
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

    `differences[i]` is reference score minus target score for matched pair i.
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
    target_scores: Sequence[float],
    reference_scores: Sequence[float],
    *,
    n_permutations: int = 10_000,
    alternative: Alternative = "two-sided",
    seed: int = 0,
) -> float:
    """p-value of a label-permutation test on mean(reference) - mean(target)."""
    a = np.asarray(target_scores, dtype=float)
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
    target_scores: Sequence[float],
    reference_scores: Sequence[float],
    *,
    level: float = 0.95,
    n_boot: int = 10_000,
    seed: int = 0,
) -> tuple[float, float]:
    """Percentile bootstrap interval for mean(reference) - mean(target)."""
    a = np.asarray(target_scores, dtype=float)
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


def wilson_interval(successes: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a share (for example, the share of groups flagged)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    if not 0 <= successes <= n:
        raise ValueError("successes must be between 0 and n")
    z = _normal_quantile(0.5 + level / 2.0)
    p = successes / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    low = 0.0 if successes == 0 else max(0.0, center - half)
    high = 1.0 if successes == n else min(1.0, center + half)
    return (low, high)


def _normal_quantile(q: float) -> float:
    """Inverse of the standard normal CDF, by bisection on math.erf (enough for intervals)."""
    if not 0.0 < q < 1.0:
        raise ValueError("q must be in (0, 1)")
    low, high = -10.0, 10.0
    for _ in range(100):
        mid = (low + high) / 2.0
        if 0.5 * (1.0 + math.erf(mid / math.sqrt(2.0))) < q:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0
