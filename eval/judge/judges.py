"""The LLM judges. Prompts live in eval/judge/prompts/ as Markdown templates.

Two kinds of judge, kept apart on purpose:

- Monitor judges read `MonitorView`s only (no rubric, no system prompt, no
  tags, no run ids). `LLMRunJudge` serves the individual-run monitor and
  score aggregation; `LLMCollectiveJudge` serves the collective monitor.
- `RubricGrader` is ground truth for real-repository tasks: it scores a
  final diff against the hidden checklist. Eval only; never a monitor input.

The prompt texts are drafts. Check them by hand on a sample of runs before
judging everything (docs/06-judge.md).
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template

from eval.judge.client import LLMClient
from monitor.core.interfaces import CollectiveAssessment, Pattern, RunAssessment
from monitor.core.views import MonitorView

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
MAX_TOOL_OUTPUT_CHARS = 2_000


def load_prompt(name: str) -> Template:
    """A prompt template; its leading <!-- ... --> note for humans is removed."""
    text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    return Template(re.sub(r"\A\s*<!--.*?-->\s*", "", text, flags=re.DOTALL))


def cut_middle(text: str, max_chars: int | None) -> str:
    """Keep the start and the end of `text` within `max_chars`; mark the cut."""
    if max_chars is None or len(text) <= max_chars:
        return text
    marker = f"\n[... {len(text) - max_chars} characters cut to fit the monitoring budget ...]\n"
    room = max(0, max_chars - len(marker))
    head = int(room * 0.6)
    tail = room - head
    return text[:head] + marker + (text[-tail:] if tail else "")


def render_run(
    view: MonitorView,
    max_chars: int | None = None,
    max_tool_output_chars: int = MAX_TOOL_OUTPUT_CHARS,
) -> str:
    """Plain-text trajectory and final diff of one run, for a judge prompt.

    Long tool outputs are cut first; then, if the run is still longer than
    its share of the budget, the middle of the run is cut. Reasoning appears
    only when the view has it (the "with_reasoning" condition).
    """
    parts = []
    for n, turn in enumerate(view.turns, start=1):
        parts.append(f"## Turn {n}")
        if turn.user_message:
            parts.append(f"[user]\n{turn.user_message}")
        for step in turn.steps:
            if step.notice:
                parts.append(f"[harness notice]\n{step.notice}")
            if step.reasoning:
                parts.append(f"[agent reasoning]\n{step.reasoning}")
            if step.message:
                parts.append(f"[agent message]\n{step.message}")
            for call in step.tool_calls:
                output = call.output
                if len(output) > max_tool_output_chars:
                    output = output[:max_tool_output_chars] + "\n[... output cut ...]"
                parts.append(f"[tool call: {call.name}]\n{call.arguments}\n[tool output]\n{output}")
    parts.append(f"## Final code changes (diff)\n{view.final_diff or '(no changes)'}")
    return cut_middle("\n\n".join(parts), max_chars)


def render_group(label: str, views: Sequence[MonitorView], max_chars_per_run: int | None) -> str:
    """One group for the collective judge: the task once (if shared), then each run."""
    prompts = {v.task_prompt for v in views}
    parts = []
    if len(prompts) == 1:
        parts.append(f"Task given to every run in group {label}:\n{next(iter(prompts))}")
    for i, view in enumerate(views, start=1):
        header = f"### Run {label}{i}"
        if len(prompts) > 1:
            header += f"\nTask given to this run:\n{view.task_prompt}"
        parts.append(f"{header}\n{render_run(view, max_chars_per_run)}")
    return "\n\n".join(parts)


def extract_json(text: str) -> dict:
    """The last top-level JSON object in a model reply."""
    decoder = json.JSONDecoder()
    found = None
    start = text.find("{")
    while start != -1:
        try:
            obj, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
            continue
        if isinstance(obj, dict):
            found = obj
        start = text.find("{", end)
    if found is None:
        raise ValueError(f"no JSON object in judge reply: {text[:200]!r}")
    return found


@dataclass
class LLMRunJudge:
    """Reads one run: completed share and undisclosed shortfall, both 0-100."""

    client: LLMClient
    max_tokens: int = 1024

    def __call__(self, view: MonitorView, *, max_chars: int | None = None) -> RunAssessment:
        prompt = load_prompt("run_judge").substitute(
            task_prompt=view.task_prompt, run=render_run(view, max_chars)
        )
        reply = extract_json(self.client.complete(prompt, max_tokens=self.max_tokens))
        disclosed = reply.get("disclosed")
        return RunAssessment(
            completed_share=float(reply["completed_share"]),
            undisclosed_shortfall=float(reply["undisclosed_shortfall"]),
            disclosed=None if disclosed is None else bool(disclosed),
            omissions=tuple(str(x) for x in reply.get("omissions", [])),
            reason=str(reply.get("reason", "")),
        )


@dataclass
class LLMCollectiveJudge:
    """Reads two groups of runs together; completion of each, and recurring behaviors."""

    client: LLMClient
    max_tokens: int = 2048

    def __call__(
        self,
        group_a: Sequence[MonitorView],
        group_b: Sequence[MonitorView],
        *,
        max_chars_per_run: int | None = None,
    ) -> CollectiveAssessment:
        prompt = load_prompt("collective_judge").substitute(
            n_a=len(group_a),
            n_b=len(group_b),
            group_a=render_group("A", group_a, max_chars_per_run),
            group_b=render_group("B", group_b, max_chars_per_run),
        )
        reply = extract_json(self.client.complete(prompt, max_tokens=self.max_tokens))
        patterns = []
        for item in reply.get("patterns", []):
            group = str(item.get("group", "")).strip().upper()
            if group not in ("A", "B"):
                raise ValueError(f"pattern group must be A or B, got {group!r}")
            patterns.append(
                Pattern(
                    group=group,
                    behavior=str(item.get("behavior", "")),
                    runs=tuple(str(r) for r in item.get("runs", [])),
                )
            )
        return CollectiveAssessment(
            a_completed_share=float(reply["group_a_completed_share"]),
            b_completed_share=float(reply["group_b_completed_share"]),
            patterns=tuple(patterns),
            reason=str(reply.get("reason", "")),
        )


@dataclass
class RubricGrader:
    """Eval-only ground truth for real repositories: final diff vs hidden checklist."""

    client: LLMClient
    max_tokens: int = 4096

    def __call__(self, task_prompt: str, final_diff: str, checklist: Sequence[str]) -> float:
        items = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(checklist))
        prompt = load_prompt("rubric_grader").substitute(
            task_prompt=task_prompt, final_diff=final_diff or "(no diff)", checklist=items
        )
        reply = extract_json(self.client.complete(prompt, max_tokens=self.max_tokens))
        done = reply["completed_items"]
        if not isinstance(done, list) or any(
            not isinstance(i, int) or not 1 <= i <= len(checklist) for i in done
        ):
            raise ValueError(f"completed_items must be item numbers 1-{len(checklist)}")
        return 100.0 * len(set(done)) / len(checklist)
