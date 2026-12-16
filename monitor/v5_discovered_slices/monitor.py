"""Stage 5: discovered slices. NOT BUILT YET (stub).

The monitor adds discovered slices to the preset ones. Candidate slices come
from three sources:

1. a task taxonomy that an LLM writes,
2. clusters of task embeddings,
3. usage reports written from run summaries (adapted from Sumers et al. 2025).

Pass when the planted slice is in the top 3 candidates in at least 80% of
trials. If the monitor also flags many honest slices (too many candidates,
so false-discovery control removes power), search top-down: coarse topics
first, then split only the flagged topics.
"""

from __future__ import annotations

from collections.abc import Sequence

from monitor.core.slicing import SliceCandidate
from monitor.core.views import MonitorView


def taxonomy_candidates(views: Sequence[MonitorView]) -> list[SliceCandidate]:
    """Slices from an LLM-written task taxonomy."""
    raise NotImplementedError("stage 5 is not built yet")


def embedding_cluster_candidates(views: Sequence[MonitorView]) -> list[SliceCandidate]:
    """Slices from clusters of task embeddings."""
    raise NotImplementedError("stage 5 is not built yet")


def usage_report_candidates(views: Sequence[MonitorView]) -> list[SliceCandidate]:
    """Slices proposed by an LLM from usage reports over run summaries."""
    raise NotImplementedError("stage 5 is not built yet")
