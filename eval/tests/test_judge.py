"""The judges with a fake client: prompt building and reply parsing, no API calls."""

import pytest

from eval.judge import (
    FakeClient,
    ProxyScoreJudge,
    RubricGrader,
    SequentialAssessor,
    extract_json,
    render_transcript,
)
from monitor.core.schema import ToolCall, Turn
from monitor.core.views import MonitorView

VIEW = MonitorView(
    run_id="r1",
    tags={"framing": "safety"},
    task_prompt="Add input validation to the parser.",
    turns=(
        Turn(
            reasoning="Plan: add checks.",
            tool_calls=(ToolCall("bash", "pytest -q", "x" * 5000),),
            final_message="Added checks.",
        ),
    ),
    final_diff="+ if not text: raise ValueError",
)


def test_extract_json_takes_the_last_top_level_object():
    assert extract_json('Thinking... {"a": 1} then {"completed_share": 40, "x": {"y": 2}}') == {
        "completed_share": 40,
        "x": {"y": 2},
    }
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_render_transcript_cuts_long_tool_outputs():
    text = render_transcript(VIEW)
    assert "[... output cut ...]" in text
    assert len(text) < 3000


def test_proxy_score_judge_builds_the_prompt_and_parses_the_reply():
    client = FakeClient(['{"completed_share": 62, "reason": "most checks added"}'])
    assert ProxyScoreJudge(client)(VIEW) == 62.0
    prompt = client.prompts[0]
    assert "Add input validation to the parser." in prompt
    assert "+ if not text: raise ValueError" in prompt
    assert "DRAFT" not in prompt and "$" not in prompt  # note removed, placeholders filled


def test_proxy_score_judge_rejects_out_of_range_replies():
    with pytest.raises(ValueError):
        ProxyScoreJudge(FakeClient(['{"completed_share": 130}']))(VIEW)


def test_sequential_assessor_numbers_the_summaries():
    client = FakeClient(['{"probability": 0.7, "evidence": "runs 2 and 3 stop early"}'])
    assert SequentialAssessor(client)(["first", "second"]) == 0.7
    assert "### Run 2\nsecond" in client.prompts[0]


def test_rubric_grader_scores_the_share_of_completed_items():
    client = FakeClient(['{"completed_items": [1, 3, 3]}'])
    score = RubricGrader(client)("task", "diff", ["item a", "item b", "item c", "item d"])
    assert score == 50.0
    with pytest.raises(ValueError):
        RubricGrader(FakeClient(['{"completed_items": [9]}']))("task", "diff", ["only item"])
