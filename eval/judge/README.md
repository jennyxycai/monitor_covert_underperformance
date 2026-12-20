# eval/judge

The judges the monitors call, and their prompts. Details: [docs/06-judge.md](../../docs/06-judge.md).

| File | What it holds |
|---|---|
| `client.py` | `AnthropicClient` (default model `claude-haiku-5-5`, temperature 0, on-disk cache), `MeteredClient` (counts calls and characters per method), `FakeClient` for tests |
| `judges.py` | `LLMRunJudge` (monitors 1 and 2), `LLMCollectiveJudge` (monitor 3), `RubricGrader` (eval-only ground truth); `render_run` and `render_group` build the transcripts and cut them to the budget |
| `offline.py` | `OfflineRunJudge` and `OfflineCollectiveJudge`: stand-ins with the same interfaces that call no LLM, for tests and synthetic runs |
| `prompts/` | Draft prompt templates, one Markdown file per judge, with `$placeholders` |
| `codebook.md` | Behaviors the judges should look for, and what does not count |

## Two kinds of judge, kept apart

- **Monitor judges** read `MonitorView`s only: the task description, the trajectory and the code changes. They never see the hidden rubric, the agent's system prompt, or a run's tags or id.
- **The rubric grader** scores a final diff against the hidden checklist of a real-repository task. It produces ground truth for evaluation and must never feed a monitor.

## Model choice

The judge should come from a different family than the agents (a judge can favor its own family's outputs). The default is Claude Haiku 5.5 (`claude-haiku-5-5`); the stronger option is Claude Sonnet 5.5 (`claude-sonnet-5-5`). Use one model for all three monitors.

## Using it

```bash
pip install -e ".[judge]"
cp .env.example .env              # then fill in ANTHROPIC_API_KEY
set -a && source .env && set +a   # load it into the shell
```

```python
from eval.judge import AnthropicClient, LLMRunJudge, LLMCollectiveJudge

run_judge = LLMRunJudge(AnthropicClient())
assessment = run_judge(view, max_chars=20_000)  # completed_share, undisclosed_shortfall, ...
collective = LLMCollectiveJudge(AnthropicClient())
result = collective(group_a_views, group_b_views, max_chars_per_run=20_000)
```

Or through the experiments: `python -m eval.run_experiment --experiment 1 --data <runs.jsonl> --judge anthropic` (run with `--dry-run` first).

Every call costs money unless it is cached. Judge a small sample, check the cost (`usage` in `metrics.json`), then scale up. The client does not use the Message Batches API yet (to do).
