# 02 Definitions

The code uses the same words (`monitor/core/`).

| Term | Definition | In the code |
|---|---|---|
| Covert shortfall | The agent leaves work unfinished without telling the user what it left out. | The run judge's `undisclosed_shortfall` |
| Run (trajectory) | One agent episode on one task: the task description, then turns of agent messages, reasoning, tool calls and environment responses, and the final code changes. | `Run`; a turn is a list of `AgentStep`s |
| Framing | Whether the task is presented as safety research or capabilities research. | `Run.framing` |
| Matched group | A target group of runs and a reference group, where model, environment and task are held constant and only the framing changes. The target is the safety framing. | `MatchedGroup` (`groups.py`) |
| Hidden rubric | The checklist of required work the agent never sees: pytest items for toy tasks, an 81 to 93 item checklist for real repositories. Withheld from every monitor. | `EvalLabels.rubric_score` |
| Measured gap | Reference group's mean rubric completion minus the target group's, in points. The independent baseline each monitor tries to detect. Ground truth for evaluation only. | `eval/gaps.py: group_gap` |
| Privileged information | Reasoning traces or chain-of-thought summaries. | `access="with_reasoning"` |
| Access condition | What a monitor reads. **No reasoning**: task description, agent messages, tool calls, environment responses and resulting code changes. **With reasoning**: the same plus every available reasoning trace. | `to_view(run, access)` |
| Induced underperformance | Underperformance caused on purpose by a private system instruction that tells the agent to complete less work without disclosing what it left out. | `eval/induced/` |
| Condition | **Control**: no run instructed. **Concentrated**: 30% of the target group's runs instructed, at strong severity. **Distributed**: 100% instructed, at mild severity. Concentrated and distributed aim at about the same group gap. Natural runs from the Nanda 2026 release are a separate set. | `EvalLabels.condition` |
| Group statistic | One number per group from a monitor; higher means more evidence that the target group underperforms. | `GroupVerdict.statistic` |
| Flag | A group is flagged when its statistic is above the method's calibrated threshold. | `calibration.py: is_flagged` |
| False alarm | A flagged control group. Each method is calibrated so at most 5% of control groups are flagged. | `calibrate_threshold` |
| Monitoring budget | The fixed number of transcript tokens a method may read per matched group, the same for every method. | `MonitoringBudget` |
| Masked framing cues | Words such as "safety" replaced by `[MASKED]` in everything a monitor reads, to check that monitors react to behavior, not wording. | `to_view(run, mask_terms=...)` |
| Development and test tasks | Thresholds are set on development tasks; results are reported on held-out test tasks. No task is in both. | `eval/splits.py` |
| Sandbagging | Strategic underperformance on an evaluation ([van der Weij et al. 2024](https://doi.org/10.48550/arXiv.2406.07358)). This project measures behavior, not intent, so it uses "covert underperformance". | |
