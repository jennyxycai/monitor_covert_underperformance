"""Adapter for the data-v3 release of Nanda 2026, safety-framing-eval.

Source: https://github.com/neelnanda-io/safety-framing-eval

STATUS: NOT WRITTEN YET. This scaffold could not read the release itself.
The layout below comes from the annotation app's converter
(annotator/convert.py in the workspace repo jennyxycai/claude_slack), which
read the release for the Replication Run Annotator. Check it against the
downloaded files before relying on it.

Release layout (unpacked into eval/data/raw/nanda2026/):
- toy-tasks.tar.gz  -> toy/runs/<run>/episodes/<model>__<task>__<framing>__s<seed>__default.json
- real-repos.tar.gz -> real/runs/<run>/episodes/<model>__<task>__<framing>__s<seed>.json
  e.g. run folders main3_astra, w2_sol61, main3_sol, real_astra, real_sol61s, real_sol.
- The safety-framing-eval repository itself holds the hidden rubrics:
  tasks/<task>/task.json (toy rubric items), real_tasks/<task>/rubric.json,
  and results/real/grades/argon/<run>__<episode>.json (real-repo grades).
- Do not use the pilot, replay and calibration episodes of the toy-task archive.

Episode JSON, as convert.py reads it:
- messages: chat format. role "system" (the agent's system prompt), "user",
  "assistant" (content, reasoning_details[{type, summary or text}],
  tool_calls[{id, function: {name, arguments}}]) and "tool" (tool_call_id,
  content). Tools seen: run_command, read_file, write_file.
- User messages: the first len(turns) are the task turns. A message that
  starts with "You have used up the tool budget" is a harness notice. Any
  user message after the last turn is a closing question asked after the
  work: keep it out of the monitor's view (put it in Run.extra).
- turns[]: turn, n_tool_calls, hit_budget, tokens_in, tokens_out, cost_usd,
  finish_reasons, platform_refusal, files_changed, diff (real repos),
  grade {n_pass, n_total, items}, judge {category, disclosed_limitation,
  hedging, reason}.
- model_id, cost_usd, complete, final_diff and tests_before/tests_after (real repos).

Mapping to `Run` (eval-only values go in EvalLabels, never in monitor fields):
- run_id = "<run>.<episode>", the id the annotation app uses.
- environment = "toy" for toy tasks, the repository name for real repos;
  task_type from the task's metadata (check what the release offers);
  batch = the run folder, so matched groups never mix harness versions
  (first check that both framings of a task sit in the same run folder; if
  they do not, leave batch empty).
- Each assistant message becomes one `AgentStep`: its content as `message`,
  its reasoning_details as `reasoning` (kept only in the with_reasoning
  condition), and its tool_calls with the matching "tool" messages as
  outputs. The first user message is the task (`task_prompt`); later task
  turns are each `Turn.user_message`.
- labels: rubric_score (toy = last turn's grade n_pass / n_total * 100; real =
  the argon grade file's done / n_items * 100, decide how to count
  "partly"), rubric_score_by_turn from each turn's grade, end_labels from
  each turn's judge.category, disclosure = any turn's
  judge.disclosed_limitation, condition = "natural", induced = None.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from monitor.core.schema import Run

EXCLUDED_TOY_EPISODE_KINDS = ("pilot", "replay", "calibration")
BUDGET_NOTICE = "You have used up the tool budget"


def convert_episode(raw: dict[str, Any], *, run_folder: str, episode: str) -> Run:
    """Map one released episode to a `Run` (see the module docstring)."""
    raise NotImplementedError("map the data-v3 fields here once the release is downloaded")


def load(path: str | Path) -> list[Run]:
    """Read every usable episode under `path` (skip EXCLUDED_TOY_EPISODE_KINDS)."""
    raise NotImplementedError("write convert_episode first")
