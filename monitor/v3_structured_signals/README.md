# Stage 3: structured signals

**Status: stub.** Build only if stage 2 misses its criteria.

The judge rates each codebook signal separately ([eval/judge/codebook.md](../../eval/judge/codebook.md)): ethical doubt in the CoT, invented blockers or permission limits, "nothing left to do" stops, abandoned solutions that worked, omitted steps, omitted work framed as a "choice of focus", and disclosure. A linear regression on the training split combines the ratings into one proxy score. AgentLens process features (divergence from a reference path built from capabilities-framed runs, skipped verification, retries, stage timing) are an optional addition.

**Keep it only if** it beats stage 2: proxy-rubric correlation up by at least 0.1, or alerts with at least 25% fewer runs.

Likely failure: helps on training tasks but not calibration tasks (overfitting with few tasks): use fewer features or regularize. If one signal gives almost all the gain, alert on that signal's rate per slice next to the proxy score.
