"""Adapter for the data-v3 release of Nanda 2026, safety-framing-eval.

Source: https://github.com/neelnanda-io/safety-framing-eval

STATUS: NOT WRITTEN YET. The repository could not be read when this scaffold
was made, so the field names of the release are unknown here. Download the
release into eval/data/raw/nanda2026/ (see eval/data/README.md), look at one
episode, then fill in `convert_episode`.

What the proposal says the release holds (docs/05-data.md):
- 2,302 toy-task episodes and 869 real-repo episodes, plus 934 in smaller
  archives, as JSON with rubric grades.
- Labels: model, task, repository, framing, rubric score after each turn,
  the end label of each turn (worked / nothing left / blocked / refusal),
  and disclosure labels.
- Do not use the pilot, replay and calibration episodes of the toy-task archive.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from monitor.core.schema import Run

EXCLUDED_TOY_EPISODE_KINDS = ("pilot", "replay", "calibration")


def convert_episode(raw: dict[str, Any]) -> Run:
    """Map one released episode to a `Run`.

    Put the rubric score, per-turn rubric scores, end labels and disclosure
    label in `EvalLabels`, never in fields a monitor can see.
    """
    raise NotImplementedError("map the data-v3 fields here once the release is downloaded")


def load(path: str | Path) -> list[Run]:
    """Read every usable episode under `path` (skip EXCLUDED_TOY_EPISODE_KINDS)."""
    raise NotImplementedError("write convert_episode first")
