# eval/judge

LLM judges and their prompts. Details: [docs/06-judge.md](../../docs/06-judge.md).

| File | What it holds |
|---|---|
| `client.py` | `AnthropicClient` (default model `claude-haiku-5-5`, temperature 0, on-disk cache) and `FakeClient` for tests |
| `judges.py` | `ProxyScoreJudge` (stage 2), `RunSummarizer` and `SequentialAssessor` (stage 1b), `RubricGrader` (eval-only ground truth) |
| `prompts/` | Draft prompt templates, one Markdown file per judge, with `$placeholders` |
| `codebook.md` | Draft list of the signals the judge must find, and the annotation tags |

## Two kinds of judge, kept apart

- **Monitor judges** read a `MonitorView` only: the transcript, the final diff and the task spec. They never see the hidden rubric or the agent's system prompt. The monitor may use them.
- **The rubric grader** scores a final diff against the hidden checklist of a real-repository task. It produces ground truth for evaluation and must never feed the monitor.

## Model choice

The judge must come from a different family than the agent (a judge can favor its own family's outputs). The agents are OpenAI and DeepSeek models, so the default is Claude Haiku 5.5 (`claude-haiku-5-5`) and the stronger option is Claude Sonnet 5.5 (`claude-sonnet-5-5`).

## Using it

```bash
pip install -e ".[judge]"
cp .env.example .env              # then fill in ANTHROPIC_API_KEY
set -a && source .env && set +a   # load it into the shell
```

```python
from eval.judge import AnthropicClient, ProxyScoreJudge

judge = ProxyScoreJudge(AnthropicClient())
score = judge(view)  # 0-100; cached under eval/results/judge_cache/
```

Every call costs money unless it is cached. Judge a small sample, check the cost, then scale up. The budget assumes the Message Batches API, which the client does not use yet (to do).

## Before trusting a judge

1. Cohen's kappa against the 20 hand-annotated runs, per tag: aim for at least 0.6.
2. Check 30 judge labels by hand.
3. Proxy validity on the calibration split: Spearman with the rubric of at least 0.5.
