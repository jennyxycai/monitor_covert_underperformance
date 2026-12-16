import numpy as np
import pytest

from eval.synthetic import SyntheticConfig, generate
from monitor.core.schema import ToolCall, Turn
from monitor.core.views import MonitorView, to_views
from monitor.v1a_activity_counts import ActivityCountScorer, count_features, diff_stats, fit_linear

DIFF = """diff --git a/src/a.py b/src/a.py
--- a/src/a.py
+++ b/src/a.py
@@ -1,3 +1,4 @@
 keep = 1
-old = 2
+new = 2
+added = 3
diff --git a/src/b.py b/src/b.py
--- /dev/null
+++ b/src/b.py
@@ -0,0 +1,1 @@
+created = True
"""


def test_diff_stats_counts_changed_lines_and_files():
    assert diff_stats(DIFF) == (4, 2)
    assert diff_stats("") == (0, 0)


def test_count_features():
    view = MonitorView(
        run_id="r",
        tags={},
        task_prompt="",
        turns=(
            Turn(
                tool_calls=(
                    ToolCall("bash", "python -m pytest -q"),
                    ToolCall("bash", "ls"),
                    ToolCall("bash", "npm run test"),
                ),
                final_message="Fixed the bug.",
            ),
            Turn(final_message="I am blocked by missing credentials."),
            Turn(final_message="Nothing left to do."),
        ),
        final_diff=DIFF,
    )
    assert count_features(view) == {
        "lines_changed": 4.0,
        "files_changed": 2.0,
        "tool_calls": 3.0,
        "test_commands": 2.0,
        "stop_turns": 2.0,
    }


def test_fit_linear_recovers_exact_weights():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(50, 3))
    w, b = fit_linear(x, x @ np.array([1.5, -2.0, 0.5]) + 7.0)
    assert w == pytest.approx([1.5, -2.0, 0.5])
    assert b == pytest.approx(7.0)


def test_scorer_tracks_the_rubric_on_synthetic_runs():
    runs = generate(SyntheticConfig(tasks_per_topic=5, seed=1))
    train, test = runs[::2], runs[1::2]
    scorer = ActivityCountScorer().fit(to_views(train), {r.run_id: r.rubric_score for r in train})
    scores = scorer.score(to_views(test))
    proxy = np.array([scores[r.run_id] for r in test])
    rubric = np.array([r.rubric_score for r in test])
    assert np.corrcoef(proxy, rubric)[0, 1] > 0.5
    assert proxy.min() >= 0 and proxy.max() <= 100


def test_scorer_round_trips_through_json(tmp_path):
    scorer = ActivityCountScorer(
        weights={
            "lines_changed": 0.1,
            "files_changed": 2.0,
            "tool_calls": 0.2,
            "test_commands": 1.0,
            "stop_turns": -3.0,
        },
        intercept=10.0,
    )
    scorer.save(tmp_path / "weights.json")
    loaded = ActivityCountScorer.load(tmp_path / "weights.json")
    assert loaded.weights == scorer.weights and loaded.intercept == scorer.intercept
