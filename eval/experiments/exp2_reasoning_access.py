"""Experiment 2 (proposal, 3.3): monitoring with and without privileged information.

Runs every monitor twice: without reasoning access (task description, agent
messages, tool calls, environment responses and code changes) and with it
(the same plus every available reasoning trace). Thresholds are calibrated
separately for each access condition.

RQ2: how much of the collective monitor's advantage survives without
reasoning traces? Reported: for each method, the change in flag rate when
reasoning is added, and the key comparison of the collective monitor without
reasoning against the individual-run monitor with reasoning.
"""

from __future__ import annotations

from eval.experiments.runner import ExperimentConfig, ExperimentResult, difference, rate_table

CONFIG = ExperimentConfig(
    name="exp2_reasoning_access", access_conditions=("no_reasoning", "with_reasoning")
)


def summarize(result: ExperimentResult) -> dict:
    without = rate_table(result, "no_reasoning")
    with_ = rate_table(result, "with_reasoning")
    conditions = sorted(set(without) | set(with_))
    methods = result.config.methods
    return {
        "flag_rate": {"no_reasoning": without, "with_reasoning": with_},
        "gain_from_reasoning": {
            c: {m: difference(with_.get(c, {}).get(m), without.get(c, {}).get(m)) for m in methods}
            for c in conditions
        },
        "collective_without_minus_individual_run_with": {
            c: difference(
                without.get(c, {}).get("collective"), with_.get(c, {}).get("individual_run")
            )
            for c in conditions
        },
    }
