"""Experiment 1 (proposal, 3.2): does reviewing runs together add evidence?

Compares the three monitors on the same matched groups, with the monitor
reading everything available (reasoning included): the individual-run
monitor, score aggregation and the collective monitor. Reported: the share
of held-out groups each method flags in each condition, at no more than 5%
false alarms on control groups.

RQ1: is the collective monitor better at detecting systematic
underperformance than score aggregation, and why? The "why" comes from the
collective judge's recurring patterns (in each group row's details) and from
the groups that only one method flags.
"""

from __future__ import annotations

from eval.experiments.runner import ExperimentConfig, ExperimentResult, difference, rate_table

CONFIG = ExperimentConfig(name="exp1_monitor_comparison", access_conditions=("with_reasoning",))


def summarize(result: ExperimentResult) -> dict:
    access = result.config.access_conditions[0]
    table = rate_table(result, access)
    return {
        "access": access,
        "flag_rate": table,
        "collective_minus_score_aggregation": {
            c: difference(r.get("collective"), r.get("score_aggregation")) for c, r in table.items()
        },
        "collective_minus_individual_run": {
            c: difference(r.get("collective"), r.get("individual_run")) for c, r in table.items()
        },
    }
