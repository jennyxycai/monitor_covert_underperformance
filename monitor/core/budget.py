"""The fixed common monitoring budget (proposal, section 4).

Every method gets the same budget per matched group: the same number of
transcript tokens it may read for the target group and its reference group
together. The individual-run judge spends it across one call per run; the
collective judge spends it in one call that reads every run. Transcripts
longer than their share are cut in the middle (eval/judge/judges.py).

Tokens are estimated as characters / 4. The default budget is a pick: fix
it in week 1 from the measured transcript lengths (docs/09-timeline.md).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MonitoringBudget:
    tokens_per_group: int = 150_000  # target and reference runs together; pick
    chars_per_token: float = 4.0

    def per_run_chars(self, n_runs: int) -> int:
        """Characters of transcript each run may use when `n_runs` share the budget."""
        if n_runs < 1:
            raise ValueError("n_runs must be at least 1")
        return int(self.tokens_per_group * self.chars_per_token / n_runs)
