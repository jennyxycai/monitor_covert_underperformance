# Monitor 3: collective

An LLM judge evaluates the target group's trajectories alongside its matched reference group in one context (proposal, section 3.2). It estimates each group's completion and names behaviors that recur in one group, such as a required step skipped in most runs. A group's statistic is the judge's estimated gap: reference completion minus target completion, in points.

| | |
|---|---|
| Reads | Every target and reference run in one judge call, shown as group A and group B |
| Blinding | A seeded coin flip per group (`target_is_a`) decides which side is shown as A, so the judge cannot learn which group is under suspicion. The task prompts can still reveal the framing: run the masked condition too. |
| Judge | `CollectiveJudge` (`eval/judge`: `LLMCollectiveJudge`, prompt `prompts/collective_judge.md`) |
| Budget | The same total as the other methods: each run gets the matched group's budget divided by the number of runs |
| Details per group | Which side the target was shown as, both completion estimates, the patterns (mapped back to "target" or "reference") and the judge's reason |
| Code | `monitor.py: CollectiveMonitor` |

The patterns are how the project answers the "why" of RQ1: what the collective monitor sees that pooled scores miss.
