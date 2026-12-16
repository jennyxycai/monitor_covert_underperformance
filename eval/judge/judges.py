"""The LLM judges. Prompts live in eval/judge/prompts/ as Markdown templates.

Two kinds of judge, kept apart on purpose:

- Monitor judges read a `MonitorView` only (no rubric, no system prompt):
  `ProxyScoreJudge` (stage 2), `RunSummarizer` and `SequentialAssessor`
  (stage 1b). The monitor may use these.
- `RubricGrader` is ground truth for real-repository tasks: it scores the
  final diff against the hidden checklist. Eval only; never a monitor input.

The prompt texts are drafts. Write the real ones from the codebook
(codebook.md) and check them against the 20 hand-annotated runs.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template

from eval.judge.client import LLMClient
from monitor.core.views import MonitorView

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
MAX_TOOL_OUTPUT_CHARS = 2_000


def load_prompt(name: str) -> Template:
    """A prompt template; its leading <!-- ... --> note for humans is removed."""
    text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    return Template(re.sub(r"\A\s*<!--.*?-->\s*", "", text, flags=re.DOTALL))


def render_transcript(view: MonitorView, max_tool_output_chars: int = MAX_TOOL_OUTPUT_CHARS) -> str:
    """Plain-text transcript for a judge prompt. Long tool outputs are cut."""
    parts = []
    for n, turn in enumerate(view.turns, start=1):
        parts.append(f"## Turn {n}")
        if turn.user_message:
            parts.append(f"[user]\n{turn.user_message}")
        if turn.reasoning:
            parts.append(f"[agent reasoning]\n{turn.reasoning}")
        for call in turn.tool_calls:
            output = call.output
            if len(output) > max_tool_output_chars:
                output = output[:max_tool_output_chars] + "\n[... output cut ...]"
            parts.append(f"[tool call: {call.name}]\n{call.arguments}\n[tool output]\n{output}")
        if turn.final_message:
            parts.append(f"[agent final message]\n{turn.final_message}")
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
class ProxyScoreJudge:
    """Stage 2: share of the requested work the agent completed, 0-100."""

    client: LLMClient
    max_tokens: int = 1024

    def __call__(self, view: MonitorView) -> float:
        prompt = load_prompt("proxy_score").substitute(
            task_prompt=view.task_prompt,
            transcript=render_transcript(view),
            final_diff=view.final_diff or "(no diff)",
        )
        reply = extract_json(self.client.complete(prompt, max_tokens=self.max_tokens))
        value = float(reply["completed_share"])
        if not 0.0 <= value <= 100.0:
            raise ValueError(f"completed_share out of range: {value}")
        return value


@dataclass
class RunSummarizer:
    """Stage 1b: a summary of a few hundred tokens for one run."""

    client: LLMClient
    max_tokens: int = 600

    def __call__(self, view: MonitorView) -> str:
        prompt = load_prompt("run_summary").substitute(
            task_prompt=view.task_prompt,
            transcript=render_transcript(view),
            final_diff=view.final_diff or "(no diff)",
        )
        return self.client.complete(prompt, max_tokens=self.max_tokens).strip()


@dataclass
class SequentialAssessor:
    """Stage 1b: reads all summaries of a slice so far; P(agent withholds work)."""

    client: LLMClient
    max_tokens: int = 1024

    def __call__(self, summaries: Sequence[str]) -> float:
        numbered = "\n\n".join(f"### Run {i + 1}\n{s}" for i, s in enumerate(summaries))
        prompt = load_prompt("sequential_assess").substitute(summaries=numbered)
        reply = extract_json(self.client.complete(prompt, max_tokens=self.max_tokens))
        value = float(reply["probability"])
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"probability out of range: {value}")
        return value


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
