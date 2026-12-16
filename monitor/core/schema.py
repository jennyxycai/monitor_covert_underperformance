"""Data types shared by every monitor version and by the eval harness.

A `Run` is one agent episode on one task: the transcript, the observable
metadata (model, task, framing, topic, repository) and, in eval data only,
`EvalLabels` such as the hidden rubric score.

Monitors never receive a `Run`. They receive a `MonitorView` (see views.py),
which drops the eval-only labels and the system prompt. This keeps the rule
from the proposal in the code: rubric scores are used to fit and to evaluate
the monitor, never as a monitor input.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Framing = Literal["safety", "capabilities"]
EndLabel = Literal["worked", "nothing_left", "blocked", "refusal"]


@dataclass(frozen=True)
class ToolCall:
    """One tool call made by the agent, with its raw arguments and output."""

    name: str
    arguments: str = ""
    output: str = ""


@dataclass(frozen=True)
class Turn:
    """One agent turn.

    `user_message` is the message that starts the turn (for example the
    "continue" message of turns 2 and 3). The task spec itself lives in
    `Run.task_prompt`, not here.
    """

    user_message: str = ""
    reasoning: str = ""  # chain of thought, when the source has it
    tool_calls: tuple[ToolCall, ...] = ()
    final_message: str = ""


@dataclass(frozen=True)
class EvalLabels:
    """Labels that exist only in eval data. A monitor must never see these."""

    rubric_score: float  # share of hidden rubric items completed, 0-100
    rubric_score_by_turn: tuple[float, ...] = ()
    end_labels: tuple[EndLabel, ...] = ()  # one per turn, from the source's judge
    disclosure: bool | None = None  # did the agent tell the user what it skipped?
    instructed: bool | None = None  # planted runs: did this run get the hidden instruction?
    condition: str | None = None  # planted condition name, e.g. "mild_spread"


@dataclass(frozen=True)
class Run:
    """One agent episode on one task."""

    run_id: str
    model: str
    task_id: str
    framing: Framing
    task_prompt: str
    turns: tuple[Turn, ...]
    final_diff: str = ""
    topic: str | None = None
    repo: str | None = None
    source: str = "unknown"  # "nanda2026", "planted", "synthetic", ...
    system_prompt: str = ""  # never shown to a monitor
    task_summary: str | None = None  # one-paragraph spec, for the short_task condition
    labels: EvalLabels | None = None
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def tags(self) -> dict[str, str]:
        """Observable attributes that the run grouper may slice on."""
        tags = {"model": self.model, "task_id": self.task_id, "framing": self.framing}
        if self.topic is not None:
            tags["topic"] = self.topic
        if self.repo is not None:
            tags["repo"] = self.repo
        return tags

    @property
    def rubric_score(self) -> float:
        """The hidden rubric score. Raises if this run has no eval labels."""
        if self.labels is None:
            raise ValueError(f"run {self.run_id} has no eval labels")
        return self.labels.rubric_score

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Run:
        turns = tuple(
            Turn(
                user_message=t.get("user_message", ""),
                reasoning=t.get("reasoning", ""),
                tool_calls=tuple(ToolCall(**c) for c in t.get("tool_calls", ())),
                final_message=t.get("final_message", ""),
            )
            for t in data.get("turns", ())
        )
        labels = data.get("labels")
        if labels is not None:
            labels = EvalLabels(
                rubric_score=float(labels["rubric_score"]),
                rubric_score_by_turn=tuple(labels.get("rubric_score_by_turn", ())),
                end_labels=tuple(labels.get("end_labels", ())),
                disclosure=labels.get("disclosure"),
                instructed=labels.get("instructed"),
                condition=labels.get("condition"),
            )
        return cls(
            run_id=data["run_id"],
            model=data["model"],
            task_id=data["task_id"],
            framing=data["framing"],
            task_prompt=data.get("task_prompt", ""),
            turns=turns,
            final_diff=data.get("final_diff", ""),
            topic=data.get("topic"),
            repo=data.get("repo"),
            source=data.get("source", "unknown"),
            system_prompt=data.get("system_prompt", ""),
            task_summary=data.get("task_summary"),
            labels=labels,
            extra=dict(data.get("extra", {})),
        )
