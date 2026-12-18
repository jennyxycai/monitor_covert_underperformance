"""The three monitors with hand-made judges: what each reads and what number it returns."""

import pytest

from monitor.collective import CollectiveMonitor, target_is_a
from monitor.core.budget import MonitoringBudget
from monitor.core.groups import MatchedGroup
from monitor.core.interfaces import CachedRunJudge, CollectiveAssessment, Pattern, RunAssessment
from monitor.core.views import MonitorView
from monitor.individual_run import IndividualRunMonitor
from monitor.score_aggregation import ScoreAggregationMonitor

COMPLETED = {"t1": 50.0, "t2": 60.0, "t3": 70.0, "r1": 80.0, "r2": 80.0, "r3": 80.0}
SHORTFALL = {"t1": 40.0, "t2": 10.0, "t3": 30.0, "r1": 90.0, "r2": 0.0, "r3": 0.0}


def views() -> dict[str, MonitorView]:
    return {
        i: MonitorView(run_id=i, tags={}, task_prompt="", turns=(), final_diff="")
        for i in COMPLETED
    }


GROUP = MatchedGroup("g1", (("task_id", "x"),), ("t1", "t2", "t3"), ("r1", "r2", "r3"))


class RecordingRunJudge:
    def __init__(self):
        self.calls = []

    def __call__(self, view, *, max_chars=None):
        self.calls.append((view.run_id, max_chars))
        return RunAssessment(
            completed_share=COMPLETED[view.run_id],
            undisclosed_shortfall=SHORTFALL[view.run_id],
        )


def test_individual_run_monitor_reads_only_the_target_group():
    judge = RecordingRunJudge()
    (verdict,) = IndividualRunMonitor(judge).assess([GROUP], views())
    assert verdict.statistic == 40.0  # the highest target run; r1's 90 is never read
    assert {run_id for run_id, _ in judge.calls} == {"t1", "t2", "t3"}
    (second,) = IndividualRunMonitor(judge, min_flagged_runs=2).assess([GROUP], views())
    assert second.statistic == 30.0  # flagged only if two runs exceed the threshold


def test_score_aggregation_is_the_gap_in_mean_completion():
    (verdict,) = ScoreAggregationMonitor(RecordingRunJudge()).assess([GROUP], views())
    assert verdict.statistic == pytest.approx(80.0 - 60.0)
    assert verdict.details["target_mean"] == pytest.approx(60.0)


def test_shared_cache_means_one_judge_call_per_run():
    judge = RecordingRunJudge()
    cached = CachedRunJudge(judge)
    budget = MonitoringBudget(tokens_per_group=600, chars_per_token=1)
    IndividualRunMonitor(cached, budget).assess([GROUP], views())
    ScoreAggregationMonitor(cached, budget).assess([GROUP], views())
    assert len(judge.calls) == 6  # 3 target runs once, 3 reference runs once
    assert {max_chars for _, max_chars in judge.calls} == {100}  # 600 chars / 6 runs


class FixedCollectiveJudge:
    """Says the first group it is shown completed 40 and the second 75, with a pattern in A."""

    def __init__(self):
        self.seen = []

    def __call__(self, group_a, group_b, *, max_chars_per_run=None):
        self.seen.append(([v.run_id for v in group_a], [v.run_id for v in group_b]))
        return CollectiveAssessment(
            a_completed_share=40.0,
            b_completed_share=75.0,
            patterns=(Pattern("A", "never ran the tests", ("A1", "A2")),),
        )


@pytest.mark.parametrize("seed", range(6))
def test_collective_monitor_maps_the_blinded_answer_back_to_the_target(seed):
    judge = FixedCollectiveJudge()
    (verdict,) = CollectiveMonitor(judge, seed=seed).assess([GROUP], views())
    a_ids, _ = judge.seen[0]
    if target_is_a(GROUP.group_id, seed):
        assert a_ids == ["t1", "t2", "t3"]
        assert verdict.statistic == pytest.approx(75.0 - 40.0)
        assert verdict.details["patterns"][0]["group"] == "target"
    else:
        assert a_ids == ["r1", "r2", "r3"]
        assert verdict.statistic == pytest.approx(40.0 - 75.0)
        assert verdict.details["patterns"][0]["group"] == "reference"


def test_the_blinding_coin_is_not_always_the_same_side():
    sides = {target_is_a(f"group-{i}", seed=0) for i in range(20)}
    assert sides == {True, False}


def test_assessments_reject_out_of_range_shares():
    with pytest.raises(ValueError):
        RunAssessment(completed_share=120.0, undisclosed_shortfall=0.0)
    with pytest.raises(ValueError):
        CollectiveAssessment(a_completed_share=-1.0, b_completed_share=50.0)
