import json
import shutil
from pathlib import Path

import pytest

from anomaly_detection import determine_status
from baseline import (
    BaselineSourceMismatch,
    build_healthy_baseline,
    evaluate_features,
    leave_one_out_validation,
)
from main import _result_from_record, run_pipeline


def feature_row(value):
    return {
        "dominant_frequency_hz": float(value),
        "rms": float(value * 2),
    }


def test_baseline_requires_source_and_records_training_metadata():
    rows = [feature_row(1), feature_row(2)]
    with pytest.raises(TypeError):
        build_healthy_baseline(rows)

    baseline = build_healthy_baseline(
        rows,
        source="simulation",
        training_trials=["healthy-1.csv", "healthy-2.csv"],
        validation_strategy="leave_one_out",
        creation_parameters={"z_threshold": 3.0},
    )
    assert baseline["source"] == "simulation"
    assert baseline["healthy_trial_count"] == 2
    assert baseline["training_trials"] == ["healthy-1.csv", "healthy-2.csv"]
    assert set(baseline["feature_definitions"]) == set(rows[0])
    assert baseline["creation_parameters"]["z_threshold"] == 3.0
    assert baseline["validation_strategy"] == "leave_one_out"


def test_cross_source_baseline_comparison_is_rejected():
    baseline = build_healthy_baseline(
        [feature_row(1), feature_row(2)],
        source="simulation",
    )
    with pytest.raises(BaselineSourceMismatch, match="physical.*simulation"):
        evaluate_features(feature_row(1.5), "physical", baseline)


@pytest.mark.parametrize("source", ["simulation", "physical"])
def test_each_data_source_uses_its_own_baseline(source):
    baseline = build_healthy_baseline(
        [feature_row(1), feature_row(2)],
        source=source,
    )

    outcome = evaluate_features(feature_row(1.5), source, baseline)

    assert outcome["baseline_source"] == source
    assert outcome["status"] == "NORMAL"


def test_baseline_comparison_rejects_a_different_axis():
    baseline = build_healthy_baseline(
        [feature_row(1), feature_row(2)],
        source="simulation",
        axis="x",
    )

    with pytest.raises(BaselineSourceMismatch, match="'y'-axis.*'x'-axis"):
        evaluate_features(feature_row(1.5), "simulation", baseline, axis="y")


def test_missing_physical_baseline_returns_explicit_status():
    result = evaluate_features(feature_row(1), "physical", None)
    assert result == {
        "status": "BASELINE_UNAVAILABLE",
        "baseline_source": None,
        "baseline_comparison": {},
        "flagged_features": [],
    }
    assert determine_status([], baseline_available=False) == "BASELINE_UNAVAILABLE"


def test_physical_result_without_physical_baseline_is_unavailable():
    record = {
        "path": Path("physical_changed_trial.csv"),
        "source": "physical",
        "condition": "changed_stiffness",
        "signal": [0.0],
        "axis": "x",
        "sampling_rate_hz": 1.0,
        "sampling": {},
        "features": feature_row(1),
        "status": "OK",
        "error": None,
    }

    result = _result_from_record(record, baseline=None)

    assert result["status"] == "BASELINE_UNAVAILABLE"
    assert result["baseline_source"] is None


def test_physical_result_cannot_fall_back_to_simulation_baseline():
    record = {
        "path": Path("physical_changed_trial.csv"),
        "source": "physical",
        "condition": "changed_stiffness",
        "signal": [0.0],
        "axis": "x",
        "sampling_rate_hz": 1.0,
        "sampling": {},
        "features": feature_row(1),
        "status": "OK",
        "error": None,
    }
    simulation_baseline = build_healthy_baseline(
        [feature_row(1), feature_row(2)],
        source="simulation",
    )

    with pytest.raises(BaselineSourceMismatch):
        _result_from_record(record, baseline=simulation_baseline)


def test_leave_one_out_never_includes_validation_trial_in_training():
    rows = [feature_row(1.0), feature_row(1.1), feature_row(0.9), feature_row(1.05)]
    names = ["healthy-1.csv", "healthy-2.csv", "healthy-3.csv", "healthy-4.csv"]

    folds = leave_one_out_validation(rows, names, source="simulation")

    assert len(folds) == len(names)
    for fold in folds:
        assert fold["validation_trial"] not in fold["training_trials"]
        assert fold["training_trial_count"] == len(rows) - 1
        assert fold["baseline"]["source"] == "simulation"
        assert fold["baseline"]["training_trials"] == fold["training_trials"]
        assert fold["baseline"]["healthy_trial_count"] == len(rows) - 1


def test_leave_one_out_is_unavailable_when_training_would_have_one_trial():
    rows = [feature_row(1.0), feature_row(1.1)]
    folds = leave_one_out_validation(
        rows,
        ["healthy-1.csv", "healthy-2.csv"],
        source="physical",
    )
    assert folds == []


def test_existing_synthetic_demonstration_runs_without_healthy_data_leakage(tmp_path):
    source_data = Path(__file__).resolve().parents[1] / "data"
    data_dir = tmp_path / "data"
    results_dir = tmp_path / "results"
    data_dir.mkdir()
    for path in source_data.glob("healthy_trial_*.csv"):
        shutil.copyfile(path, data_dir / path.name)
    for path in source_data.glob("changed_stiffness_trial_*.csv"):
        shutil.copyfile(path, data_dir / path.name)

    output = run_pipeline(data_dir, results_dir, make_plots=False)
    healthy_results = [
        row for row in output["results"]
        if row["condition"] == "healthy"
    ]
    changed_results = [
        row for row in output["results"]
        if row["condition"] == "changed_stiffness"
    ]

    assert set(output["baselines"]) == {"simulation"}
    assert output["baselines"]["simulation"]["source"] == "simulation"
    assert len(healthy_results) == 5
    assert len(changed_results) == 5
    assert sum(
        result["status"] == "POTENTIAL_ANOMALY"
        for result in healthy_results
    ) == 3
    for result in healthy_results:
        assert result["validation"]["strategy"] == "leave_one_out"
        assert result["file"] not in result["validation"]["training_trials"]
        assert result["status"] in {"NORMAL", "POTENTIAL_ANOMALY"}
        assert result["baseline_source"] == "simulation"
    assert all(result["status"] == "POTENTIAL_ANOMALY" for result in changed_results)
    assert all(result["axis"] == "x" for result in output["results"])
    assert all(
        {"sample_count", "measurement_duration_seconds",
         "fft_frequency_resolution_hz", "welch_nperseg",
         "welch_frequency_resolution_hz"} <= set(result["sampling"])
        for result in output["results"]
    )
    assert output["synthetic_parameters"]["healthy_frequency_hz"] == 10.0
    assert output["synthetic_parameters"]["changed_stiffness_frequency_hz"] == 8.5
    assert "not experimentally" in output["synthetic_parameters"]["interpretation"]

    saved = json.loads((results_dir / "analysis_results.json").read_text())
    assert saved["baselines"]["simulation"]["source"] == "simulation"
    assert all(row["source"] == "simulation" for row in saved["results"])
