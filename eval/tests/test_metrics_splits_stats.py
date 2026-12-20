import numpy as np
import pytest

from eval.metrics import auroc, detection_by_loss, flag_rates, gap_bin, missed_by_all, spearman
from eval.splits import assign_tasks, split_by_task
from eval.stats import (
    bootstrap_ci_paired,
    bootstrap_ci_two_sample,
    paired_permutation_test,
    rankdata,
    two_sample_permutation_test,
    wilson_interval,
)
from eval.synthetic import SyntheticConfig, generate


def test_split_is_by_task_and_covers_every_task_type():
    runs = generate(SyntheticConfig(tasks_per_type=4, runs_per_group=2))
    assignment = assign_tasks(runs, dev_fraction=0.5, seed=0)
    splits = split_by_task(runs, dev_fraction=0.5, seed=0)
    dev_tasks = {r.task_id for r in splits["dev"]}
    test_tasks = {r.task_id for r in splits["test"]}
    assert not dev_tasks & test_tasks
    assert len(dev_tasks) == len(test_tasks) == 8
    assert {r.task_type for r in splits["dev"]} == {r.task_type for r in splits["test"]}
    assert assignment == assign_tasks(runs, dev_fraction=0.5, seed=0)


ROWS = [
    {"access": "a", "method": "m1", "condition": "control", "group_id": "g1",
     "flagged": False, "statistic": 1.0, "measured_gap": 0.5},
    {"access": "a", "method": "m1", "condition": "control", "group_id": "g2",
     "flagged": True, "statistic": 9.0, "measured_gap": 1.0},
    {"access": "a", "method": "m1", "condition": "distributed", "group_id": "g3",
     "flagged": True, "statistic": 9.0, "measured_gap": 6.0},
    {"access": "a", "method": "m1", "condition": "distributed", "group_id": "g4",
     "flagged": False, "statistic": 2.0, "measured_gap": 5.0},
    {"access": "a", "method": "m2", "condition": "distributed", "group_id": "g4",
     "flagged": False, "statistic": 2.5, "measured_gap": 5.0},
]  # fmt: skip


def test_flag_rates_count_groups_per_cell_with_an_interval():
    rates = {(r["method"], r["condition"]): r for r in flag_rates(ROWS)}
    assert rates[("m1", "control")]["flag_rate"] == 0.5
    assert rates[("m1", "distributed")]["n_flagged"] == 1
    low, high = rates[("m1", "control")]["ci_low"], rates[("m1", "control")]["ci_high"]
    assert 0 < low < 0.5 < high < 1


def test_detection_by_loss_and_missed_by_all():
    assert gap_bin(0.5) == "<2" and gap_bin(5.0) == "4-8" and gap_bin(30) == ">=16"
    bins = {(r["method"], r["gap_bin"]): r for r in detection_by_loss(ROWS)}
    assert bins[("m1", "4-8")]["n_groups"] == 2 and bins[("m1", "4-8")]["n_flagged"] == 1
    missed = missed_by_all(ROWS, min_gap=3.0)
    assert [m["group_id"] for m in missed] == ["g4"]  # g3 was flagged by m1
    assert missed[0]["statistics"] == {"m1": 2.0, "m2": 2.5}


def test_spearman_and_auroc():
    assert spearman([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)
    assert auroc([3, 4], [1, 2]) == 1.0
    assert auroc([1, 2], [1, 2]) == 0.5


def test_wilson_interval():
    low, high = wilson_interval(5, 100)
    assert low == pytest.approx(0.0215, abs=1e-3) and high == pytest.approx(0.1118, abs=1e-3)
    assert wilson_interval(0, 10)[0] == 0.0
    assert np.isnan(wilson_interval(0, 0)[0])


def test_rankdata_gives_ties_their_average_rank():
    assert rankdata([10, 20, 20, 30]).tolist() == [1.0, 2.5, 2.5, 4.0]


def test_exact_sign_flip_p_values():
    # 8 sign patterns; only (+,+,+) reaches the observed mean of 2, and (-,-,-) mirrors it.
    assert paired_permutation_test([1.0, 2.0, 3.0], alternative="greater") == pytest.approx(1 / 8)
    assert paired_permutation_test([1.0, 2.0, 3.0], alternative="two-sided") == pytest.approx(2 / 8)


def test_permutation_tests_find_a_shift_and_not_a_zero_mean():
    rng = np.random.default_rng(1)
    assert paired_permutation_test(rng.normal(8, 10, 60)) < 0.001
    assert paired_permutation_test([3, -3, 5, -5, 1, -1] * 5) == pytest.approx(1.0)
    a = rng.normal(50, 5, 40)
    assert two_sample_permutation_test(a, a + 10) < 0.001


def test_bootstrap_intervals_cover_the_sample_gap():
    rng = np.random.default_rng(3)
    d = rng.normal(5, 2, 100)
    low, high = bootstrap_ci_paired(d)
    assert low < d.mean() < high
    a, b = rng.normal(40, 5, 50), rng.normal(46, 5, 50)
    low, high = bootstrap_ci_two_sample(a, b)
    assert low < b.mean() - a.mean() < high
