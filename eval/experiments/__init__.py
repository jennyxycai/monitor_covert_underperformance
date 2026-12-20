"""The proposal's three experiments, on one shared runner (runner.py).

| key | module                    | proposal section                                    |
|-----|---------------------------|-----------------------------------------------------|
| 1   | exp1_monitor_comparison   | 3.2 three monitors on the same matched groups       |
| 2   | exp2_reasoning_access     | 3.3 with and without reasoning traces               |
| 3   | exp3_diffusion            | 3.4 concentrated vs distributed underperformance     |
"""

from eval.experiments import exp1_monitor_comparison, exp2_reasoning_access, exp3_diffusion
from eval.experiments.runner import (
    METHODS,
    ExperimentConfig,
    ExperimentResult,
    Judges,
    run_experiment,
)

EXPERIMENTS = {
    "1": exp1_monitor_comparison,
    "2": exp2_reasoning_access,
    "3": exp3_diffusion,
}

__all__ = [
    "EXPERIMENTS",
    "METHODS",
    "ExperimentConfig",
    "ExperimentResult",
    "Judges",
    "run_experiment",
]
