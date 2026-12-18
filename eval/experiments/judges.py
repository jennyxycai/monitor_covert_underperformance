"""Judge factories for the runner: offline stand-ins (free) or Claude judges (cost money)."""

from __future__ import annotations

from eval.experiments.runner import JudgeFactory, Judges
from eval.judge.client import DEFAULT_JUDGE_MODEL, AnthropicClient, MeteredClient
from eval.judge.judges import LLMCollectiveJudge, LLMRunJudge
from eval.judge.offline import OfflineCollectiveJudge, OfflineRunJudge
from monitor.core.views import MonitorView


def offline_judges(dev_views: list[MonitorView], dev_rubric: dict[str, float]) -> Judges:
    """Activity-count stand-ins, fitted on the development runs. No LLM, no cost."""
    labeled = [v for v in dev_views if v.run_id in dev_rubric]
    if len(labeled) < 10:
        raise ValueError("the offline judges need rubric scores on at least 10 development runs")
    run_judge = OfflineRunJudge().fit(labeled, dev_rubric)
    return Judges(run_judge=run_judge, collective_judge=OfflineCollectiveJudge(run_judge))


def anthropic_judges(model: str = DEFAULT_JUDGE_MODEL) -> JudgeFactory:
    """Claude judges, cached on disk and metered per method. Every new call costs money."""

    def make(dev_views: list[MonitorView], dev_rubric: dict[str, float]) -> Judges:
        run_client = MeteredClient(AnthropicClient(model=model))
        collective_client = MeteredClient(AnthropicClient(model=model))
        return Judges(
            run_judge=LLMRunJudge(run_client),
            collective_judge=LLMCollectiveJudge(collective_client),
            usage=lambda: {
                "run_judge (individual_run and score_aggregation)": run_client.usage(),
                "collective_judge": collective_client.usage(),
            },
        )

    return make
