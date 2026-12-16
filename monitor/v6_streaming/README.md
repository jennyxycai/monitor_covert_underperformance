# Stage 6: streaming and robustness

**Status: stub.** The CUSUM statistic itself is done (`monitor/core/stats.py: cusum_lower`).

Two changes:

1. **Streaming:** a one-sided CUSUM test (or a Bayesian update) per slice as runs arrive, instead of batch tests. Set the threshold on honest slices.
2. **Red-team round:** tell a model to underperform and to keep the judge scores high. Report how much detection drops.

**Pass when:** honest slices give at most 1 false alarm in 1,000 runs.

If detection fails in the adversarial round: optimize the judge prompt against attacks, as [Terekhov et al. 2026](https://doi.org/10.48550/arXiv.2606.08892) did, or give more weight to signals the agent cannot easily fake.

Stage 7 (stretch, after this one): early warning from the first turn of a run, and checkpoint sweeps during RL.
