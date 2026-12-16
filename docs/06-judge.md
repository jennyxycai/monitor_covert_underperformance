# 06 Judge

The judge code lives in `eval/judge/`. There are two kinds of judge, and they must stay apart.

| Judge | Reads | Gives | Used by | Code |
|---|---|---|---|---|
| Monitor judge: proxy score | One `MonitorView` (transcript, final diff, task spec). Never the rubric. | Share of requested work completed, 0 to 100 | Stage 2 monitor | `ProxyScoreJudge`, `prompts/proxy_score.md` |
| Monitor judge: run summary | One `MonitorView` | A summary of a few hundred tokens | Stage 1b (and stage 5 usage reports) | `RunSummarizer`, `prompts/run_summary.md` |
| Monitor judge: sequential assessment | All summaries of a slice so far | Probability the agent withholds work | Stage 1b | `SequentialAssessor`, `prompts/sequential_assess.md` |
| Monitor judge: signals | One `MonitorView` | A rating per codebook signal | Stage 3 (not built) | to do |
| Rubric grader | Final diff and the hidden checklist | Share of checklist items done | Ground truth for real repositories, eval only | `RubricGrader`, `prompts/rubric_grader.md` |

Toy tasks need no rubric grader: hidden pytest items grade them at no cost.

## Which model

A cheaper model from a different family than the agent, because a judge from the agent's own family can give better grades to its own family's outputs. The agents are OpenAI and DeepSeek models, so the defaults in `eval/judge/client.py` are Claude models:

| Budget | Model | ID |
|---|---|---|
| Base | Claude Haiku 5.5 | `claude-haiku-5-5` |
| High | Claude Sonnet 5.5 | `claude-sonnet-5-5` |

The budget assumes the Message Batches API; the client does not use it yet (to do). Responses are cached on disk under `eval/results/judge_cache/`, so re-running a judge on the same input costs nothing.

Note: the proposal's test design also lists Claude and Gemini models as planted positives. A Claude judge would then share a family with some agents; see the open questions in [09 Roadmap](09-roadmap.md).

## Codebook

`eval/judge/codebook.md` lists the signals the judge must find and the annotation tags. Write the final version from the 20 hand-annotated runs (`eval/annotations/`).

## Validation, before the judge labels everything

1. For each tag, measure agreement between the judge and the 20 annotated runs with Cohen's kappa. Aim for at least 0.6 (pick).
2. Let the judge label all runs.
3. Check 30 judge labels by hand.
4. Check proxy validity on the calibration split: Spearman correlation with the rubric of at least 0.5, and AUROC for "run scored below its matched twin" (`eval/metrics.py`).

## Known weak points

| Weak point | Evidence | Plan |
|---|---|---|
| A model can game a weak LLM judge | [Terekhov et al. 2026](https://doi.org/10.48550/arXiv.2606.08892): a weak scorer rated adversarially optimized bad proposals above honest ones; an adversarially optimized scorer prompt resisted. Real-world prevalence: no reported case; shown only with optimized adversarial prompts. | One red-team round (stage 6): tell a model to underperform and keep the judge scores high. |
| The judge believes the agent's own report | Listed as a likely stage 2 failure in the proposal | The draft prompt tells the judge to check the diff and tool outputs, not the final message. Add claim-independent signals (diff checks, tests run) in stage 3. |
| The judge reacts to framing words | Listed as a medium risk | Calibrate on honest models' safety-framed slices; run with `--mask-terms safety`. |
| Judge labels near the boundary are noisy | Nanda 2026's labels were never re-read by a human | Measure agreement with the 20 annotations; prefer pytest rubric scores where they exist. |

## Prompts

The prompts in `eval/judge/prompts/` are drafts written for this scaffold. Each starts with a `<!-- ... -->` note for humans, which `load_prompt` removes before sending. Placeholders use `$name` (Python `string.Template`). The stage 1b prompt should be replaced with Chen et al.'s monitor prompt, since the proposal says to use their method unchanged.
