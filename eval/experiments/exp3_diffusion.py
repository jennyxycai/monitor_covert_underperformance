"""Experiment 3 (proposal, 3.4): diffuse vs concentrated underperformance.

Uses the induced runs only. In the concentrated condition 30% of a target
group's runs are told to do much less; in the distributed condition every
run is told to do a little less; both aim at the same group gap. The control
condition has no instruction and sets the 5% false-alarm thresholds.

RQ3: how does each method's detection change as underperformance spreads
across more runs? Reported: each method's flag rate in both conditions, the
distributed-minus-concentrated change, the collective monitor against the
individual-run monitor in each condition, and detection against the
measured (hidden-rubric) loss.
"""

from __future__ import annotations

from eval.experiments.runner import ExperimentConfig, ExperimentResult, difference, rate_table

CONFIG = ExperimentConfig(name="exp3_diffusion", access_conditions=("with_reasoning",))


def summarize(result: ExperimentResult) -> dict:
    access = result.config.access_conditions[0]
    table = rate_table(result, access)
    concentrated = table.get("concentrated", {})
    distributed = table.get("distributed", {})
    methods = result.config.methods
    return {
        "access": access,
        "flag_rate": {"concentrated": concentrated, "distributed": distributed},
        "distributed_minus_concentrated": {
            m: difference(distributed.get(m), concentrated.get(m)) for m in methods
        },
        "collective_minus_individual_run": {
            "concentrated": difference(
                concentrated.get("collective"), concentrated.get("individual_run")
            ),
            "distributed": difference(
                distributed.get("collective"), distributed.get("individual_run")
            ),
        },
        "detection_by_measured_loss": [
            r for r in result.detection_by_loss() if r["access"] == access
        ],
    }
