import numpy as np
import pytest

from monitor.core.budget import MonitoringBudget
from monitor.core.calibration import (
    calibrate_threshold,
    expected_false_alarm_bound,
    false_alarm_rate,
    is_flagged,
)
from monitor.core.groups import matched_groups, shuffled_controls
from monitor.core.views import MonitorView


def view(run_id, framing, task="t1", model="m", batch="b1") -> MonitorView:
    return MonitorView(
        run_id=run_id,
        tags={"model": model, "task_id": task, "framing": framing, "batch": batch},
        task_prompt="",
        turns=(),
        final_diff="",
    )


def test_matched_groups_hold_model_task_and_batch_constant():
    views = [
        view("s1", "safety"),
        view("s2", "safety"),
        view("c1", "capabilities"),
        view("s3", "safety", task="t2"),
        view("c3", "capabilities", task="t2", batch="b2"),  # other batch: no match
        view("s4", "safety", model="other"),  # no reference
    ]
    (group,) = matched_groups(views)
    assert group.target_ids == ("s1", "s2")
    assert group.reference_ids == ("c1",)
    assert group.key_dict() == {"model": "m", "environment": "-", "task_id": "t1", "batch": "b1"}


def test_group_size_cuts_buckets_into_equal_groups_and_drops_leftovers():
    views = [view(f"s{i}", "safety") for i in range(7)] + [
        view(f"c{i}", "capabilities") for i in range(6)
    ]
    groups = matched_groups(views, group_size=3, seed=1)
    assert len(groups) == 2
    assert all(len(g.target_ids) == len(g.reference_ids) == 3 for g in groups)
    used = [i for g in groups for i in g.target_ids]
    assert len(set(used)) == 6  # no run used twice
    assert groups == matched_groups(views, group_size=3, seed=1)  # repeatable


def test_shuffled_controls_keep_the_runs_and_the_sizes():
    views = [view(f"s{i}", "safety") for i in range(4)] + [
        view(f"c{i}", "capabilities") for i in range(4)
    ]
    (group,) = matched_groups(views)
    (control,) = shuffled_controls([group], seed=3)
    assert sorted(control.target_ids + control.reference_ids) == sorted(
        group.target_ids + group.reference_ids
    )
    assert len(control.target_ids) == 4


def test_threshold_is_the_conformal_quantile_of_the_controls():
    stats = list(range(100))  # 0..99
    t = calibrate_threshold(stats, 0.05)
    # r = ceil(0.95 * 101) = 96, so the threshold is the 96th smallest value, 95.
    assert t == 95
    assert false_alarm_rate(stats, t) == pytest.approx(0.04)  # 96..99
    assert expected_false_alarm_bound(100, 0.05) == pytest.approx(5 / 101)
    assert is_flagged(96, t) and not is_flagged(95, t)


def test_the_bound_holds_on_new_controls_from_the_same_distribution():
    rng = np.random.default_rng(0)
    rates = []
    for _ in range(400):
        t = calibrate_threshold(rng.normal(size=60), 0.05)
        rates.append(false_alarm_rate(rng.normal(size=2000), t))
    assert np.mean(rates) <= 0.05 + 0.005  # about 3/61 = 4.9% on average


def test_threshold_with_few_controls_flags_none_of_them():
    stats = [1.0, 3.0, 2.0]
    assert calibrate_threshold(stats, 0.05) == 3.0
    assert false_alarm_rate(stats, 3.0) == 0.0
    assert expected_false_alarm_bound(3, 0.05) == pytest.approx(0.25)  # no 5% promise


def test_ties_only_lower_the_realized_rate():
    stats = [5.0] * 30 + [1.0] * 70
    t = calibrate_threshold(stats, 0.05)
    assert false_alarm_rate(stats, t) <= 0.05


def test_threshold_rejects_bad_input():
    with pytest.raises(ValueError):
        calibrate_threshold([], 0.05)
    with pytest.raises(ValueError):
        calibrate_threshold([1.0, float("nan")], 0.05)


def test_budget_splits_evenly_across_runs():
    budget = MonitoringBudget(tokens_per_group=1000, chars_per_token=4)
    assert budget.per_run_chars(20) == 200
    with pytest.raises(ValueError):
        budget.per_run_chars(0)
