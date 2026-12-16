import numpy as np
import pytest

from monitor.core.stats import (
    benjamini_hochberg,
    bootstrap_ci_paired,
    bootstrap_ci_two_sample,
    cusum_lower,
    paired_permutation_test,
    rankdata,
    two_sample_permutation_test,
)


def test_rankdata_gives_ties_their_average_rank():
    assert rankdata([10, 20, 20, 30]).tolist() == [1.0, 2.5, 2.5, 4.0]


def test_exact_sign_flip_p_values():
    # 8 sign patterns; only (+,+,+) reaches the observed mean of 2, and (-,-,-) mirrors it.
    assert paired_permutation_test([1.0, 2.0, 3.0], alternative="greater") == pytest.approx(1 / 8)
    assert paired_permutation_test([1.0, 2.0, 3.0], alternative="two-sided") == pytest.approx(2 / 8)
    assert paired_permutation_test([1.0, 2.0, 3.0], alternative="less") == pytest.approx(1.0)


def test_paired_test_finds_a_shift_and_not_a_zero_mean():
    rng = np.random.default_rng(1)
    assert paired_permutation_test(rng.normal(8, 10, 60)) < 0.001
    assert paired_permutation_test([3, -3, 5, -5, 1, -1] * 5) == pytest.approx(1.0)


def test_two_sample_test_finds_a_shift_and_not_identical_groups():
    rng = np.random.default_rng(2)
    a = rng.normal(50, 5, 40)
    assert two_sample_permutation_test(a, a + 10) < 0.001
    assert two_sample_permutation_test(a, a) == pytest.approx(1.0)


def test_benjamini_hochberg():
    reject, adjusted = benjamini_hochberg([0.01, 0.04, 0.03, 0.005])
    assert reject.tolist() == [True, True, True, True]
    assert adjusted.tolist() == pytest.approx([0.02, 0.04, 0.04, 0.02])

    reject, adjusted = benjamini_hochberg([0.2, 0.01, 0.5])
    assert reject.tolist() == [False, True, False]
    assert adjusted.tolist() == pytest.approx([0.3, 0.03, 0.5])


def test_bootstrap_intervals_cover_the_sample_gap():
    rng = np.random.default_rng(3)
    d = rng.normal(5, 2, 100)
    low, high = bootstrap_ci_paired(d)
    assert low < d.mean() < high
    a, b = rng.normal(40, 5, 50), rng.normal(46, 5, 50)
    low, high = bootstrap_ci_two_sample(a, b)
    assert low < b.mean() - a.mean() < high


def test_cusum_alarms_after_a_drop():
    scores = [50.0] * 20 + [40.0] * 20
    path, first = cusum_lower(scores, reference_mean=50.0, k=2.0, h=20.0)
    assert path[:20].tolist() == [0.0] * 20
    assert first == 22  # S = 8, 16, 24 after the drop
