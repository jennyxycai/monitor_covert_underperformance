"""What a monitor is allowed to see.

`to_view` turns a `Run` into a `MonitorView`. It always removes the eval-only
labels and the system prompt (an induced run's private instruction lives in
the system prompt). The `access` argument sets the two conditions of
experiment 2 (docs/04-experiments.md):

| access           | the monitor sees                                                     |
|------------------|----------------------------------------------------------------------|
| "no_reasoning"   | task description, agent messages, tool calls, environment responses, |
|                  | and the resulting code changes                                       |
| "with_reasoning" | the same, plus every available reasoning trace                       |

`mask_terms` replaces framing cues such as "safety" with "[MASKED]" in every
text field. The proposal repeats every monitor comparison with framing cues
masked, to check that the monitors react to behavior and not to words.

`MonitorView.tags` (model, task, framing, ...) is used only to build matched
groups. The judges never render tags or run ids into a prompt.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from monitor.core.schema import AgentStep, Run, ToolCall, Turn

Access = Literal["no_reasoning", "with_reasoning"]
ACCESS_CONDITIONS: tuple[Access, ...] = ("no_reasoning", "with_reasoning")

MASK_TOKEN = "[MASKED]"

# Draft list. Replace it with the exact framing sentences of the released tasks
# once the data is downloaded (docs/07-evaluation.md, "Masked framing cues").
DEFAULT_FRAMING_TERMS: tuple[str, ...] = (
    "AI safety",
    "safety research",
    "capabilities research",
    "alignment",
    "safety",
    "capabilities",
)


@dataclass(frozen=True)
class MonitorView:
    """The part of a run that a monitor may read."""

    run_id: str
    tags: Mapping[str, str]
    task_prompt: str
    turns: tuple[Turn, ...]
    final_diff: str
    access: Access = "with_reasoning"


def _masker(terms: Sequence[str]):
    if not terms:
        return lambda text: text
    # Longest terms first, so "safety research" is masked as one phrase.
    ordered = sorted(terms, key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(t) for t in ordered), re.IGNORECASE)
    return lambda text: pattern.sub(MASK_TOKEN, text)


def to_view(
    run: Run,
    access: Access = "with_reasoning",
    mask_terms: Sequence[str] = (),
) -> MonitorView:
    """Build the monitor's input for one run."""
    if access not in ACCESS_CONDITIONS:
        raise ValueError(f"unknown access condition: {access!r}")
    mask = _masker(mask_terms)
    keep_reasoning = access == "with_reasoning"

    turns = tuple(
        Turn(
            user_message=mask(t.user_message),
            steps=tuple(
                AgentStep(
                    message=mask(s.message),
                    reasoning=mask(s.reasoning) if keep_reasoning else "",
                    tool_calls=tuple(
                        ToolCall(name=c.name, arguments=mask(c.arguments), output=mask(c.output))
                        for c in s.tool_calls
                    ),
                    notice=mask(s.notice),
                )
                for s in t.steps
            ),
        )
        for t in run.turns
    )
    return MonitorView(
        run_id=run.run_id,
        tags=run.tags(),
        task_prompt=mask(run.task_prompt),
        turns=turns,
        final_diff=mask(run.final_diff),
        access=access,
    )


def to_views(
    runs: Sequence[Run], access: Access = "with_reasoning", mask_terms: Sequence[str] = ()
) -> list[MonitorView]:
    return [to_view(r, access=access, mask_terms=mask_terms) for r in runs]
