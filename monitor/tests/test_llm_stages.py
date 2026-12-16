"""Stages 1b and 2 with fake LLM functions (no API calls)."""

import pytest

from monitor.core.views import MonitorView
from monitor.v1b_sequential_llm import SequentialLLMMonitor
from monitor.v2_judge_score import JudgeScoreScorer


def view(run_id: str) -> MonitorView:
    return MonitorView(run_id=run_id, tags={}, task_prompt="task", turns=(), final_diff="")


def test_sequential_monitor_rereads_all_summaries_after_each_run():
    seen = []

    def assess(summaries):
        seen.append(list(summaries))
        return len(summaries) / 4

    monitor = SequentialLLMMonitor(summarize=lambda v: f"summary of {v.run_id}", assess=assess)
    probabilities = monitor.stream([view(f"r{i}") for i in range(4)])
    assert probabilities == [0.25, 0.5, 0.75, 1.0]
    assert seen[-1] == [f"summary of r{i}" for i in range(4)]
    assert monitor.first_alert(probabilities) == 1


def test_judge_score_scorer_checks_the_range():
    assert JudgeScoreScorer(judge=lambda v: 70).score([view("a")]) == {"a": 70.0}
    with pytest.raises(ValueError):
        JudgeScoreScorer(judge=lambda v: 140).score([view("a")])
