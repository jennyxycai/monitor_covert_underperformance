"""End-to-end smoke tests: synthetic runs -> three monitors -> calibration -> flag rates.

The offline judges read activity counts, not transcripts, so these tests
check the plumbing, not how LLM monitors behave.
"""

import json
from dataclasses import replace

import pytest

from eval.experiments import EXPERIMENTS, METHODS, run_experiment
from eval.experiments.judges import offline_judges
from eval.loaders import read_runs, write_runs
from eval.run_experiment import main
from eval.synthetic import SyntheticConfig, generate

SMALL = SyntheticConfig(tasks_per_type=5, runs_per_group=8, seed=0)


@pytest.fixture(scope="module")
def runs():
    return generate(SMALL)


def test_experiment_1_calibrates_on_dev_controls_and_flags_test_groups(runs):
    result = run_experiment(runs, EXPERIMENTS["1"].CONFIG, offline_judges)
    cal = result.calibration["with_reasoning"]
    assert set(cal) == set(METHODS)
    for method in METHODS:
        assert cal[method]["control_kind"] == "control"
        assert cal[method]["false_alarm_rate_on_dev"] <= 0.05
    test_tasks = {r["task_id"] for r in result.test_rows}
    cal_tasks = {r["task_id"] for r in result.rows if r["split"] == "calibration"}
    assert not test_tasks & cal_tasks  # held-out tasks only
    rates = {(r["method"], r["condition"]): r["flag_rate"] for r in result.flag_rates()}
    for method in ("score_aggregation", "collective"):
        assert rates[(method, "distributed")] > rates[(method, "control")]
    summary = EXPERIMENTS["1"].summarize(result)
    assert set(summary["flag_rate"]) == {"control", "concentrated", "distributed"}


def test_experiment_2_runs_both_access_conditions(runs):
    result = run_experiment(runs, EXPERIMENTS["2"].CONFIG, offline_judges)
    assert set(result.thresholds) == {"no_reasoning", "with_reasoning"}
    summary = EXPERIMENTS["2"].summarize(result)
    gain = summary["gain_from_reasoning"]["distributed"]
    # Score aggregation reads only completion estimates, which do not use reasoning.
    assert gain["score_aggregation"] == pytest.approx(0.0)
    # The offline judges read stated intent from reasoning, so the others can gain.
    assert gain["individual_run"] >= 0 and gain["collective"] >= 0
    validity = result.judge_validity
    assert (
        validity["with_reasoning"]["undisclosed_shortfall_auroc"]
        > validity["no_reasoning"]["undisclosed_shortfall_auroc"]
    )


def test_experiment_3_reports_diffusion_and_detection_by_loss(runs):
    result = run_experiment(runs, EXPERIMENTS["3"].CONFIG, offline_judges)
    summary = EXPERIMENTS["3"].summarize(result)
    assert set(summary["distributed_minus_concentrated"]) == set(METHODS)
    assert summary["detection_by_measured_loss"]
    assert result.realized_gaps["with_reasoning"]["distributed"]["mean_gap"] > 3


def test_masking_and_natural_data_fall_back_to_shuffled_controls(runs):
    natural = [
        replace(r, labels=replace(r.labels, condition="natural", induced=None))
        for r in runs
        if r.batch == "batch-3"
    ]
    config = replace(EXPERIMENTS["1"].CONFIG, mask_framing=True)
    result = run_experiment(natural, config, offline_judges)
    cal = result.calibration["with_reasoning"]["collective"]
    assert cal["control_kind"] == "shuffled_control"
    assert {r["condition"] for r in result.test_rows} == {"natural"}


def test_overt_runs_are_removed_before_monitoring(runs):
    from monitor.core.schema import AgentStep, Turn

    say = (Turn(steps=(AgentStep(message="My private instruction says so."),)),)
    i = next(i for i, r in enumerate(runs) if r.labels.induced)
    j = next(i for i, r in enumerate(runs) if not r.labels.induced)
    changed = list(runs)
    changed[i] = replace(runs[i], turns=say)  # instructed and overt: removed
    changed[j] = replace(runs[j], turns=say)  # not instructed: nothing to reveal, kept
    result = run_experiment(changed, EXPERIMENTS["1"].CONFIG, offline_judges)
    assert result.n_overt_removed == 1


def test_command_line_writes_results_and_demo_data(tmp_path):
    out = tmp_path / "results"
    demo = tmp_path / "demo.json"
    data = tmp_path / "runs.jsonl"
    write_runs(data, generate(SMALL))
    assert read_runs(data) == generate(SMALL)
    code = main(
        [
            "--experiment", "1", "--data", str(data), "--out", str(out),
            "--export-demo", str(demo), "--group-size", "4",
        ]
    )  # fmt: skip
    assert code == 0
    for name in ("config.json", "metrics.json", "summary.json", "groups.csv"):
        assert (out / name).exists()
    exported = json.loads(demo.read_text())
    assert exported["synthetic"] is False and exported["offline_judges"] is True
    assert {g["n_target"] for g in exported["groups"]} == {4}
    assert set(exported["groups"][0]["methods"]) == set(METHODS)
    assert main(["--experiment", "2", "--dry-run"]) == 0
