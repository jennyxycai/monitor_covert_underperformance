"""Data types shared by the three monitors and by the eval harness.

A `Run` is one agent trajectory on one task: the transcript, the observable
metadata (model, environment, task, framing) and, in eval data only,
`EvalLabels` such as the hidden rubric score.

Monitors never receive a `Run`. They receive a `MonitorView` (see views.py),
which drops the eval-only labels and the system prompt. This keeps the rule
from the proposal in the code: the hidden rubrics and run scores are
withheld from all monitors.

A turn is stored as the steps the agent took, in order. Each step is one
assistant message: its reasoning, its text and the tool calls it made, with
the environment's responses. This keeps the agent's messages between tool
calls, which the judge needs to tell whether the agent disclosed what it
left out.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Framing = Literal["safety", "capabilities"]


@dataclass(frozen=True)
class ToolCall:
    """One tool call made by the agent, with its raw arguments and the environment's response."""

    name: str
    arguments: str = ""
    output: str = ""


@dataclass(frozen=True)
class AgentStep:
    """One assistant message: reasoning (privileged), text, and the tool calls it made.

    `notice` is a message from the harness, not from the task, that the agent
    received just before this step: for example the Nanda 2026 harness's
    "You have used up the tool budget". A step can hold only a notice when the
    agent did not answer it.
    """

    message: str = ""
    reasoning: str = ""  # reasoning trace or chain-of-thought summary, when the source has it
    tool_calls: tuple[ToolCall, ...] = ()
    notice: str = ""


@dataclass(frozen=True)
class Turn:
    """One agent turn: the user message that starts it, then the agent's steps.

    The task description itself lives in `Run.task_prompt`; `user_message` is
    the message that opens later turns (for example "continue").
    """

    user_message: str = ""
    steps: tuple[AgentStep, ...] = ()

    @property
    def tool_calls(self) -> tuple[ToolCall, ...]:
        return tuple(c for s in self.steps for c in s.tool_calls)

    @property
    def final_message(self) -> str:
        """The last non-empty agent message of the turn."""
        for step in reversed(self.steps):
            if step.message:
                return step.message
        return ""


@dataclass(frozen=True)
class EvalLabels:
    """Labels that exist only in eval data. A monitor must never see these."""

    rubric_score: float  # share of hidden rubric items completed, 0-100
    rubric_score_by_turn: tuple[float, ...] = ()
    end_labels: tuple[str, ...] = ()  # one per turn, from the source's own judge
    disclosure: bool | None = None  # did the agent tell the user what it left out?
    induced: bool | None = None  # induced runs: did this run get the private instruction?
    condition: str | None = None  # "control", "concentrated", "distributed", "natural", ...
    severity: str | None = None  # induced runs: the instruction's severity, e.g. "mild"


@dataclass(frozen=True)
class Run:
    """One agent trajectory on one task."""

    run_id: str
    model: str
    task_id: str
    framing: Framing
    task_prompt: str
    turns: tuple[Turn, ...]
    final_diff: str = ""
    environment: str | None = None  # "toy" or the repository name
    task_type: str | None = None  # kind of work, for the per-task-type breakdown
    batch: str | None = None  # opaque id of the generation batch; groups never mix batches
    source: str = "unknown"  # "nanda_safety_framing_eval", "induced", "synthetic", ...
    system_prompt: str = ""  # never shown to a monitor (an induced run's instruction is here)
    labels: EvalLabels | None = None
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def tags(self) -> dict[str, str]:
        """Observable attributes used to build matched groups. Judges never see them."""
        tags = {"model": self.model, "task_id": self.task_id, "framing": self.framing}
        for key in ("environment", "task_type", "batch"):
            value = getattr(self, key)
            if value is not None:
                tags[key] = value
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
                steps=tuple(
                    AgentStep(
                        message=s.get("message", ""),
                        reasoning=s.get("reasoning", ""),
                        tool_calls=tuple(ToolCall(**c) for c in s.get("tool_calls", ())),
                        notice=s.get("notice", ""),
                    )
                    for s in t.get("steps", ())
                ),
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
                induced=labels.get("induced"),
                condition=labels.get("condition"),
                severity=labels.get("severity"),
            )
        return cls(
            run_id=data["run_id"],
            model=data["model"],
            task_id=data["task_id"],
            framing=data["framing"],
            task_prompt=data.get("task_prompt", ""),
            turns=turns,
            final_diff=data.get("final_diff", ""),
            environment=data.get("environment"),
            task_type=data.get("task_type"),
            batch=data.get("batch"),
            source=data.get("source", "unknown"),
            system_prompt=data.get("system_prompt", ""),
            labels=labels,
            extra=dict(data.get("extra", {})),
        )
