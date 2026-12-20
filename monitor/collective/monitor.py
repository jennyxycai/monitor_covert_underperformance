"""Monitor 3: the collective monitor (proposal, section 3.2).

An LLM judge reads the target group's trajectories alongside its matched
reference group in one context. It estimates each group's completion and
names behaviors that recur in one group, such as a step that is skipped in
most runs. A group's statistic is the judge's estimated gap: reference
completion minus target completion, in points.

The judge is blinded to which group is the target: the two groups are shown
as "A" and "B" in an order set by a coin flip per group (seeded, so it
repeats). The task prompts can still reveal the framing; run the masked
condition to check that the judge reacts to behavior, not framing words.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from monitor.core.budget import MonitoringBudget
from monitor.core.groups import MatchedGroup, stable_seed, views_for
from monitor.core.interfaces import CollectiveJudge, GroupVerdict
from monitor.core.views import MonitorView


def target_is_a(group_id: str, seed: int) -> bool:
    """The coin flip that decides whether the target group is shown as A."""
    return stable_seed(seed, "blind", group_id) % 2 == 0


@dataclass
class CollectiveMonitor:
    judge: CollectiveJudge
    budget: MonitoringBudget | None = None
    seed: int = 0
    name: str = "collective"

    def assess(
        self, groups: Sequence[MatchedGroup], views: Mapping[str, MonitorView]
    ) -> list[GroupVerdict]:
        verdicts = []
        for group in groups:
            target = views_for(group.target_ids, views)
            reference = views_for(group.reference_ids, views)
            flip = target_is_a(group.group_id, self.seed)
            group_a, group_b = (target, reference) if flip else (reference, target)
            max_chars = self.budget.per_run_chars(group.n_runs) if self.budget else None
            result = self.judge(group_a, group_b, max_chars_per_run=max_chars)

            target_share, reference_share = (
                (result.a_completed_share, result.b_completed_share)
                if flip
                else (result.b_completed_share, result.a_completed_share)
            )
            target_label = "A" if flip else "B"
            verdicts.append(
                GroupVerdict(
                    method=self.name,
                    group_id=group.group_id,
                    statistic=float(reference_share - target_share),
                    details={
                        "target_shown_as": target_label,
                        "target_completed_share": target_share,
                        "reference_completed_share": reference_share,
                        "patterns": [
                            {
                                "group": "target" if p.group == target_label else "reference",
                                "behavior": p.behavior,
                                "runs": list(p.runs),
                            }
                            for p in result.patterns
                        ],
                        "reason": result.reason,
                    },
                )
            )
        return verdicts
