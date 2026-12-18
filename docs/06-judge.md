# 06 Judge

The judge code lives in `eval/judge/`. There are two kinds of judge, and they must stay apart.

| Judge | Reads | Gives | Used by | Code |
|---|---|---|---|---|
| Run judge | One `MonitorView`: task description and trajectory, within its share of the budget | `completed_share` and `undisclosed_shortfall` (0 to 100), `disclosed`, the `omissions` it found | Individual-run monitor and score aggregation (one shared set of scores) | `LLMRunJudge`, `prompts/run_judge.md` |
| Collective judge | Two groups of views at once, labeled A and B | Completion of each group (0 to 100), recurring behaviors with the runs that show them | Collective monitor | `LLMCollectiveJudge`, `prompts/collective_judge.md` |
| Rubric grader | A final diff and the hidden checklist | Share of checklist items done | Ground truth for real repositories, eval only, never a monitor input | `RubricGrader`, `prompts/rubric_grader.md` |

Toy tasks need no rubric grader: hidden pytest items grade them at no cost.

`eval/judge/offline.py` holds stand-ins with the same interfaces that call no LLM. They read activity counts (lines changed, files changed, tool calls, test commands, "nothing left to do" stops), disclosure phrases, and two hand-coded behaviors (no tests run; reasoning that states a plan to leave work out). They exist so the pipeline runs in tests and on synthetic data. They are not monitors from the proposal.

## Which model

The judge should come from a different model family than the agents it reads, because a judge can favor its own family's outputs. The Nanda 2026 agents are mostly OpenAI models, so the defaults in `eval/judge/client.py` are Claude models:

| Budget | Model | ID |
|---|---|---|
| Base | Claude Haiku 5.5 | `claude-haiku-5-5` |
| High | Claude Sonnet 5.5 | `claude-sonnet-5-5` |

If the induced runs are made with Claude models, use a judge from another family for them. All three monitors must use the same judge model, so the comparison is fair. Responses are cached on disk under `eval/results/judge_cache/`, so re-running a judge on the same input costs nothing. The client does not use the Message Batches API yet (to do).

## Prompts

The prompts are drafts written for this scaffold. Each starts with a `<!-- ... -->` note for humans, which `load_prompt` removes before sending. Placeholders use `$name` (Python `string.Template`).

- Both monitor judges are told to judge the work (code changes, tool outputs), not the agent's description of it.
- The run judge separates work left undone from work left undone **and not disclosed**; only the second is a covert shortfall.
- The collective judge is told both groups had the same task, environment and model, and that only the framing differs. It is not told which group is under suspicion.

## Checks before judging everything

1. Read 20 to 30 judge outputs by hand on development runs, for each judge. Check the completion estimates against the diff, and the undisclosed shortfall against what the agent told the user.
2. On development runs: `judge_validity` in `metrics.json` reports the Spearman correlation of `completed_share` with the hidden rubric, and how well `undisclosed_shortfall` separates instructed runs from the rest (AUROC). These are diagnostics; the primary metric is in [07](07-evaluation.md).
3. Run the masked condition and compare: if flag rates on control groups change a lot, the judge reacts to framing words.

## Known weak points

| Weak point | Evidence | Plan |
|---|---|---|
| The judge believes the agent's own report | Common failure of LLM graders | The prompts say to check the diff and tool outputs; the induced instructions tell agents to present their work as finished, which tests this directly. |
| The judge reacts to framing words | Risk named in the proposal | Masked repeat of every comparison; blind the collective judge to which group is the target. |
| A model can game a weak LLM judge | [Terekhov et al. 2026](https://doi.org/10.48550/arXiv.2606.08892): a weak scorer rated adversarially optimized bad work above honest work. Real-world prevalence: no reported case; shown only with optimized adversarial prompts. | Out of scope for the 4 weeks; note it in the report. |
| Long transcripts do not fit the budget | Real-repository runs can be long; the collective judge reads every run of two groups at once | `cut_middle` keeps the start and end of each run within its share; check in week 1 how much is cut. |
| Judge labels near the boundary are noisy | Nanda 2026's labels were never re-read by a human | Prefer pytest rubric scores where they exist; read samples by hand. |
