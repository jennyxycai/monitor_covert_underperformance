# Stage 5: discovered slices

**Status: stub.** Answers RQ3 (localization).

The monitor adds slices it finds itself to the preset ones. Three sources of candidates:

1. A task taxonomy that an LLM writes.
2. Clusters of task embeddings.
3. Usage reports written from run summaries, adapted from [Sumers et al. 2025](https://alignment.anthropic.com/2025/summarization-for-monitoring/).

**Pass when:** the planted slice is among the top 3 candidates in at least 80% of trials (`eval/metrics.py: localization_ranks`).

If it finds the planted slice but also many honest ones (too many candidates, so false-discovery control removes power), search top-down: coarse topics first, then split only flagged topics. If it never proposes the planted slice, have an LLM write usage reports from low-scoring runs' summaries and propose slices from them.
