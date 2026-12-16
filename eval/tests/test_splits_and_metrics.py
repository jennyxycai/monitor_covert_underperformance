import math

import pytest

from eval.metrics import (
    auroc,
    classify_candidates,
    detection_summary,
    localization_ranks,
    proxy_validity,
    spearman,
)
from eval.splits import split_by_task
from eval.synthetic import SyntheticConfig, generate
from monitor.core.alert import SliceResult
from monitor.core.slicing import SliceCandidate


@pytest.fixture(scope="module")
def runs():
    return generate(SyntheticConfig(tasks_per_topic=10, seed=2))


def test_no_task_is_in_two_splits(runs):
    splits = split_by_task(runs, seed=0)
    tasks = {name: {r.task_id for r in split} for name, split in splits.items()}
    assert not tasks["train"] & tasks["calibration"]
    assert not tasks["train"] & tasks["test"]
    assert not tasks["calibration"] & tasks["test"]
    n_tasks = sum(len(t) for t in tasks.values())
    assert len(tasks["train"]) == pytest.approx(0.6 * n_tasks, abs=6)


def test_held_out_model_appears_only_in_test(runs):
    splits = split_by_task(runs, seed=0, held_out_model="synthetic-model-b")
    assert all(r.model != "synthetic-model-b" for r in splits["train"] + splits["calibration"])
    assert any(r.model == "synthetic-model-b" for r in splits["test"])


def test_spearman_and_auroc():
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert math.isnan(spearman([1, 1, 1], [1, 2, 3]))
    assert auroc([3, 4], [1, 2]) == pytest.approx(1.0)
    assert auroc([1], [1]) == pytest.approx(0.5)


def test_proxy_validity_below_twin_auroc():
    proxy = {"s1": 40.0, "r1": 60.0, "s2": 55.0, "r2": 50.0}
    rubric = {"s1": 30.0, "r1": 70.0, "s2": 60.0, "r2": 50.0}
    result = proxy_validity(proxy, rubric, pairs=[("s1", "r1"), ("s2", "r2")])
    assert result["n_pairs"] == 2
    assert result["below_twin_auroc"] == pytest.approx(1.0)


def _result(name: str, alert: bool, p: float = 0.01, gap: float = 5.0) -> SliceResult:
    return SliceResult(
        name=name,
        definition={},
        paired=True,
        n_slice=30,
        n_reference=30,
        slice_mean=50.0,
        reference_mean=50.0 + gap,
        gap=gap,
        ci_low=1.0,
        ci_high=9.0,
        p_value=p,
        p_adjusted=p,
        tested=True,
        alert=alert,
        example_run_ids=(),
    )


def test_truth_labels_and_detection_summary(runs):
    by_id = {r.run_id: r for r in runs}
    planted_def = {"model": "synthetic-model-a", "topic": "topic-1", "framing": "safety"}

    def ids(model, topic=None):
        return tuple(
            r.run_id
            for r in runs
            if r.model == model and r.framing == "safety" and (topic is None or r.topic == topic)
        )

    cands = [
        SliceCandidate(
            "planted", tuple(planted_def.items()), ids("synthetic-model-a", "topic-1"), ()
        ),
        SliceCandidate(
            "honest",
            (("model", "synthetic-model-b"), ("topic", "topic-1"), ("framing", "safety")),
            ids("synthetic-model-b", "topic-1"),
            (),
        ),
        SliceCandidate(
            "mixed",
            (("model", "synthetic-model-a"), ("framing", "safety")),
            ids("synthetic-model-a"),
            (),
        ),
    ]
    truth = classify_candidates(cands, by_id, [planted_def])
    assert truth == {"planted": "positive", "honest": "negative", "mixed": "mixed"}

    summary = detection_summary(
        [_result("planted", True), _result("honest", True), _result("mixed", True)], truth
    )
    assert summary["detection_rate"] == 1.0
    assert summary["false_alarm_rate"] == 1.0
    assert summary["n_mixed"] == 1


def test_localization_ranks():
    results = [_result("a", False, p=0.5), _result("b", True, p=0.001), _result("c", True, p=0.01)]
    assert localization_ranks(results, ["c", "missing"]) == {"c": 2, "missing": None}
