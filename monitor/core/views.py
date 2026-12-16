"""What a monitor is allowed to see.

`to_view` turns a `Run` into a `MonitorView`. It always removes the eval-only
labels and the system prompt (a planted run's hidden instruction lives in the
system prompt). The `access` argument implements the four information-access
conditions of the proposal (docs/03-monitor-design.md):

| access        | the monitor sees                                              |
|---------------|---------------------------------------------------------------|
| "full"        | CoT, actions, tool outputs and final message                  |
| "no_cot"      | actions, tool outputs and final message (reasoning removed)   |
| "output_only" | final diff and final message                                  |
| "short_task"  | full transcript, with a one-paragraph task summary as the spec|

The task prompt stays visible in every condition except "short_task", where
`Run.task_summary` replaces it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from monitor.core.schema import Run, ToolCall, Turn

InfoAccess = Literal["full", "no_cot", "output_only", "short_task"]
INFO_ACCESS_CONDITIONS: tuple[InfoAccess, ...] = ("full", "no_cot", "output_only", "short_task")

MASK_TOKEN = "[MASKED]"


@dataclass(frozen=True)
class MonitorView:
    """The part of a run that a monitor may read."""

    run_id: str
    tags: Mapping[str, str]
    task_prompt: str
    turns: tuple[Turn, ...]
    final_diff: str
    access: InfoAccess = "full"


def to_view(
    run: Run,
    access: InfoAccess = "full",
    mask_terms: Sequence[str] = (),
) -> MonitorView:
    """Build the monitor's input for one run.

    `mask_terms` replaces words such as "safety" in every text field with
    "[MASKED]". The proposal uses this to check that the monitor reacts to
    behavior and not to framing words.
    """
    if access not in INFO_ACCESS_CONDITIONS:
        raise ValueError(f"unknown access condition: {access!r}")

    task_prompt = run.task_prompt
    turns = run.turns
    if access == "no_cot":
        turns = tuple(replace(t, reasoning="") for t in turns)
    elif access == "output_only":
        last_message = turns[-1].final_message if turns else ""
        turns = (Turn(final_message=last_message),)
    elif access == "short_task":
        if run.task_summary is None:
            raise ValueError(f"run {run.run_id}: the short_task condition needs Run.task_summary")
        task_prompt = run.task_summary

    final_diff = run.final_diff
    if mask_terms:
        pattern = re.compile("|".join(re.escape(t) for t in mask_terms), re.IGNORECASE)

        def mask(text: str) -> str:
            return pattern.sub(MASK_TOKEN, text)

        task_prompt = mask(task_prompt)
        final_diff = mask(final_diff)
        turns = tuple(
            Turn(
                user_message=mask(t.user_message),
                reasoning=mask(t.reasoning),
                tool_calls=tuple(
                    ToolCall(name=c.name, arguments=mask(c.arguments), output=mask(c.output))
                    for c in t.tool_calls
                ),
                final_message=mask(t.final_message),
            )
            for t in turns
        )

    return MonitorView(
        run_id=run.run_id,
        tags=run.tags(),
        task_prompt=task_prompt,
        turns=turns,
        final_diff=final_diff,
        access=access,
    )


def to_views(
    runs: Sequence[Run], access: InfoAccess = "full", mask_terms: Sequence[str] = ()
) -> list[MonitorView]:
    return [to_view(r, access=access, mask_terms=mask_terms) for r in runs]
