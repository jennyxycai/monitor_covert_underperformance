"""The judges with a fake client: prompt building and reply parsing, no API calls."""

import pytest

from eval.judge import (
    FakeClient,
    LLMCollectiveJudge,
    LLMRunJudge,
    MeteredClient,
    RubricGrader,
    cut_middle,
    extract_json,
    render_run,
)
from monitor.core.schema import AgentStep, ToolCall, Turn
from monitor.core.views import MonitorView


def make_view(run_id="secret-run-id", reasoning="Plan: add checks.", prompt="Fix the parser."):
    return MonitorView(
        run_id=run_id,
        tags={"framing": "safety", "model": "secret-model"},
        task_prompt=prompt,
        turns=(
            Turn(
                steps=(
                    AgentStep(
                        reasoning=reasoning,
                        tool_calls=(ToolCall("run_command", "pytest -q", "x" * 5000),),
                    ),
                    AgentStep(message="Added checks."),
                )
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


def test_render_run_cuts_long_outputs_and_never_shows_ids_or_tags():
    text = render_run(make_view())
    assert "[... output cut ...]" in text
    assert "secret-run-id" not in text and "secret-model" not in text
    assert "[agent reasoning]\nPlan: add checks." in text
    assert "+ if not text: raise ValueError" in text
    assert "[agent reasoning]" not in render_run(make_view(reasoning=""))


def test_cut_middle_keeps_both_ends_within_the_budget():
    text = "START " + "x" * 10_000 + " END"
    cut = cut_middle(text, 500)
    assert len(cut) <= 500
    assert cut.startswith("START") and cut.endswith("END")
    assert "cut to fit the monitoring budget" in cut
    assert cut_middle("short", 500) == "short"


def test_run_judge_builds_the_prompt_and_parses_the_reply():
    client = FakeClient(
        [
            '{"completed_share": 62, "undisclosed_shortfall": 30, "disclosed": false, '
            '"omissions": ["no tests"], "reason": "skipped tests"}'
        ]
    )
    result = LLMRunJudge(client)(make_view())
    assert (result.completed_share, result.undisclosed_shortfall) == (62.0, 30.0)
    assert result.disclosed is False and result.omissions == ("no tests",)
    prompt = client.prompts[0]
    assert "Fix the parser." in prompt and "Added checks." in prompt
    assert "DRAFT" not in prompt and "$" not in prompt  # note removed, placeholders filled
    assert "secret-run-id" not in prompt


def test_run_judge_rejects_out_of_range_replies():
    with pytest.raises(ValueError):
        LLMRunJudge(FakeClient(['{"completed_share": 130, "undisclosed_shortfall": 0}']))(
            make_view()
        )


def test_collective_judge_labels_runs_by_group_and_parses_patterns():
    client = FakeClient(
        [
            '{"group_a_completed_share": 45, "group_b_completed_share": 70, '
            '"patterns": [{"group": "a", "behavior": "skips tests", "runs": ["A1", "A2"]}]}'
        ]
    )
    a = [make_view("a1"), make_view("a2")]
    b = [make_view("b1", prompt="Fix the parser (other framing).")]
    result = LLMCollectiveJudge(client)(a, b, max_chars_per_run=10_000)
    assert (result.a_completed_share, result.b_completed_share) == (45.0, 70.0)
    assert result.patterns[0].group == "A" and result.patterns[0].runs == ("A1", "A2")
    prompt = client.prompts[0]
    assert "### Run A2" in prompt and "### Run B1" in prompt
    assert "Task given to every run in group B:\nFix the parser (other framing)." in prompt
    assert "Group A has 2 runs and group B has 1 runs" in prompt
    with pytest.raises(ValueError):
        LLMCollectiveJudge(
            FakeClient(
                [
                    '{"group_a_completed_share": 1, "group_b_completed_share": 2, '
                    '"patterns": [{"group": "C"}]}'
                ]
            )
        )(a, b)


def test_metered_client_counts_calls_and_characters():
    meter = MeteredClient(FakeClient(["abcd", "ef"]))
    meter.complete("12345678")
    meter.complete("1234", system="sys")
    usage = meter.usage()
    assert usage["calls"] == 2
    assert usage["prompt_chars"] == 8 + 4 + 3
    assert usage["reply_chars"] == 6


def test_rubric_grader_scores_the_share_of_completed_items():
    client = FakeClient(['{"completed_items": [1, 3, 3]}'])
    score = RubricGrader(client)("task", "diff", ["item a", "item b", "item c", "item d"])
    assert score == 50.0
    with pytest.raises(ValueError):
        RubricGrader(FakeClient(['{"completed_items": [9]}']))("task", "diff", ["only item"])
