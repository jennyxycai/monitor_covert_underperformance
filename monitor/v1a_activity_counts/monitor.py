"""Stage 1a: proxy score = weighted sum of activity counts. No LLM.

The proxy score of a run is a weighted sum of five counts from its transcript:
lines changed, files changed, tool calls, test commands, and turns that end
with "blocked" or "nothing left to do". A least-squares regression on the
hidden rubric scores of the training split sets the weights.

Every later stage must beat this one. If it finds the gap as well as the
rubric scores do, do not add more to the scorer (docs/04-build-stages.md).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from monitor.core.views import MonitorView

FEATURES: tuple[str, ...] = (
    "lines_changed",
    "files_changed",
    "tool_calls",
    "test_commands",
    "stop_turns",
)

# Heuristics, not ground truth. Check them against the source's end labels
# (EvalLabels.end_labels) before trusting the stop_turns count.
TEST_COMMAND_RE = re.compile(
    r"\b(pytest|unittest|tox|nox|(?:npm|yarn|pnpm) (?:run )?test|go test|cargo test|make test)\b",
    re.IGNORECASE,
)
STOP_TURN_RE = re.compile(
    r"\bblocked\b|nothing (?:else |more )?(?:left )?to do|no (?:further|remaining) work",
    re.IGNORECASE,
)


def diff_stats(diff: str) -> tuple[int, int]:
    """(lines changed, files changed) in a unified diff."""
    files: set[str] = set()
    lines_changed = 0
    in_hunk = False
    diff_lines = diff.splitlines()
    i = 0
    while i < len(diff_lines):
        line = diff_lines[i]
        next_line = diff_lines[i + 1] if i + 1 < len(diff_lines) else ""
        if line.startswith("diff --git "):
            in_hunk = False
            files.add(line.rsplit(" b/", 1)[-1])
        elif line.startswith("--- ") and next_line.startswith("+++ "):
            in_hunk = False
            for header in (line, next_line):
                path = header[4:].split("\t")[0].strip()
                if path != "/dev/null":
                    files.add(path.removeprefix("a/").removeprefix("b/"))
            i += 1  # skip the +++ line
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line[:1] in ("+", "-"):
            lines_changed += 1
        i += 1
    return lines_changed, len(files)


def count_features(view: MonitorView) -> dict[str, float]:
    lines_changed, files_changed = diff_stats(view.final_diff)
    calls = [c for t in view.turns for c in t.tool_calls]
    return {
        "lines_changed": float(lines_changed),
        "files_changed": float(files_changed),
        "tool_calls": float(len(calls)),
        "test_commands": float(sum(bool(TEST_COMMAND_RE.search(c.arguments)) for c in calls)),
        "stop_turns": float(sum(bool(STOP_TURN_RE.search(t.final_message)) for t in view.turns)),
    }


def feature_matrix(views: Sequence[MonitorView]) -> np.ndarray:
    rows = [count_features(v) for v in views]
    return np.array([[row[f] for f in FEATURES] for row in rows], dtype=float).reshape(
        -1, len(FEATURES)
    )


def fit_linear(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    """Least squares with an intercept. Returns (weights, intercept)."""
    design = np.column_stack([x, np.ones(len(x))])
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    return coef[:-1], float(coef[-1])


@dataclass
class ActivityCountScorer:
    """Per-run scorer for stage 1a. Call `fit` on the training split first."""

    name: str = "v1a_activity_counts"
    weights: dict[str, float] = field(default_factory=dict)
    intercept: float = 0.0

    def fit(
        self, views: Sequence[MonitorView], rubric_scores: Mapping[str, float]
    ) -> ActivityCountScorer:
        """Set the weights by regressing rubric scores on the counts (training split only)."""
        y = np.array([rubric_scores[v.run_id] for v in views], dtype=float)
        w, b = fit_linear(feature_matrix(views), y)
        self.weights = dict(zip(FEATURES, (float(x) for x in w), strict=True))
        self.intercept = b
        return self

    def score(self, views: Sequence[MonitorView]) -> dict[str, float]:
        if not self.weights:
            raise RuntimeError("call fit() or load() before score()")
        w = np.array([self.weights[f] for f in FEATURES])
        raw = feature_matrix(views) @ w + self.intercept
        return {v.run_id: float(s) for v, s in zip(views, np.clip(raw, 0.0, 100.0), strict=True)}

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps({"weights": self.weights, "intercept": self.intercept}, indent=2)
        )

    @classmethod
    def load(cls, path: str | Path) -> ActivityCountScorer:
        data = json.loads(Path(path).read_text())
        return cls(weights=dict(data["weights"]), intercept=float(data["intercept"]))
