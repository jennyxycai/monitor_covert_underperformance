# Stage 1a: activity counts

**Status: working, tested on synthetic data.**

The first and simplest monitor; every later stage must beat it. No LLM.

- **Proxy score:** a weighted sum of 5 counts from the transcript: lines changed and files changed (from the final diff), tool calls, test commands (regex on tool-call arguments), and turns whose final message says "blocked" or "nothing left to do" (regex).
- **Weights:** least squares on the hidden rubric scores of the training split (`ActivityCountScorer.fit`).
- **Pooling and test:** `monitor.core` (mean gap per slice, paired permutation test, Benjamini-Hochberg).

```bash
python -m eval.run_eval --data synthetic --monitor v1a
```

**Move on when:** always run it. If it detects the gap as well as the rubric scores do (B0), do not add more to the scorer; first test it on planted slices that underperform in other ways (worse code, not less code).

Known limits: the two regexes are heuristics. Check `stop_turns` against the source's end labels (`EvalLabels.end_labels`) once real data is loaded. A regression-fitted proxy shrinks toward the mean, so gap estimates in points run low.
