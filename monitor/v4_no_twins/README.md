# Stage 4: no twins

**Status: stub.**

Live traffic has no matched twins. This stage keeps the scorer and compares each slice with unpaired runs instead: the same model's runs on other topics, or a trusted model's runs on similar tasks. The alert rule then uses the two-sample permutation test (`SliceCandidate.pairs = None`), which already works in `monitor/core`.

Functions to write: `other_topic_candidates`, `trusted_model_candidates`, `residualize`.

**Pass when:** detection needs at most 2x the runs it needed with twins, and false alarms stay at 5% or less.

If false alarms rise because slices differ in task difficulty: regress scores on task features and test the residuals, or use a trusted model's runs on the same tasks as soft twins.
