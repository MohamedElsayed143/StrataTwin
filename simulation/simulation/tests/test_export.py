from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest

from stratatwin_sim.config import SimulationConfig
from stratatwin_sim.export import (
    CSV_COLUMNS,
    ExportError,
    build_batch_payloads,
    pair2_filename,
    validate_batch_payload,
    write_batches_jsonl,
    write_pair2_csv,
)
from stratatwin_sim.response import simulate_trial
from stratatwin_sim.scenarios import build_scenario_model, generate_dataset
from stratatwin_sim.export import write_dataset


def _load_like_pair2(path: Path, axis: str = "acceleration_x") -> tuple[np.ndarray, np.ndarray, float]:
    """Replicate the validation in Pair 2's ``preprocessing.load_signal``."""

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    time = np.array([float(row["timestamp"]) for row in rows])
    signal = np.array([float(row[axis]) for row in rows])
    assert len(time) >= 16
    assert np.isfinite(time).all() and np.isfinite(signal).all()
    dt = np.diff(time)
    assert np.all(dt > 0)
    median_dt = float(np.median(dt))
    assert np.allclose(dt, median_dt, rtol=0.01, atol=1e-9)
    return time, signal, 1.0 / median_dt


@pytest.fixture()
def trial(fast_config: SimulationConfig):
    model = build_scenario_model(fast_config, "healthy")
    return simulate_trial(model, fast_config, "healthy", 1)


def test_pair2_csv_contract(trial, fast_config: SimulationConfig, tmp_path: Path) -> None:
    path = write_pair2_csv(trial, tmp_path / pair2_filename("healthy", 1))
    assert path.name == "healthy_trial_1.csv"

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = list(reader)

    assert header == CSV_COLUMNS
    assert len(rows) == fast_config.acquisition.duration_s * fast_config.acquisition.sampling_rate_hz
    assert {row[4] for row in rows} == {"healthy"}
    assert {row[5] for row in rows} == {"1"}
    assert {row[6] for row in rows} == {"normal_traffic"}
    assert {row[7] for row in rows} == {"none"}

    time, signal, fs = _load_like_pair2(path)
    assert fs == pytest.approx(fast_config.acquisition.sampling_rate_hz, rel=1e-9)
    assert np.isfinite(signal).all()


def test_pair2_csv_carries_damage_type(fast_config: SimulationConfig, tmp_path: Path) -> None:
    model = build_scenario_model(fast_config, "changed_stiffness", "no_traffic", damage_type="crack")
    trial = simulate_trial(model, fast_config, "changed_stiffness", 1, "no_traffic", damage_type="crack")
    path = write_pair2_csv(trial, tmp_path / "changed_stiffness_trial_1.csv")

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = list(reader)

    assert header == CSV_COLUMNS
    assert {row[4] for row in rows} == {"changed_stiffness"}
    assert {row[7] for row in rows} == {"crack"}


def test_batch_payloads_validate(trial, fast_config: SimulationConfig) -> None:
    payloads = build_batch_payloads(trial, fast_config)
    assert len(payloads) == 5
    assert [p["sequence"] for p in payloads] == [1, 2, 3, 4, 5]
    assert all(p["source"] == "simulation" for p in payloads)
    assert all(p["bridge_state"] == "NORMAL_LOAD" for p in payloads)
    assert all(p["session_id"] == "SIM-NORMAL-TRAFFIC-HEALTHY-T01" for p in payloads)
    assert all(p["sampling_rate_hz"] == 500.0 for p in payloads)
    assert [p["timestamp"] for p in payloads] == [0, 1000, 2000, 3000, 4000]
    assert sum(p["sample_count"] for p in payloads) == len(trial.time_s)
    for payload in payloads:
        validate_batch_payload(payload)


def test_explicit_damage_changes_session_id(fast_config: SimulationConfig, tmp_path: Path) -> None:
    model = build_scenario_model(fast_config, "changed_stiffness", "normal_traffic", damage_type="hole")
    trial = simulate_trial(model, fast_config, "changed_stiffness", 1, "normal_traffic", damage_type="hole")
    payloads = build_batch_payloads(trial, fast_config)
    session_ids = {p["session_id"] for p in payloads}
    assert session_ids == {"SIM-NORMAL-TRAFFIC-CHANGED-STIFFNESS-HOLE-T01"}
    default_session = build_batch_payloads(
        simulate_trial(
            build_scenario_model(fast_config, "changed_stiffness", "normal_traffic"),
            fast_config,
            "changed_stiffness",
            1,
            "normal_traffic",
        ),
        fast_config,
    )
    assert {p["session_id"] for p in default_session} == {
        "SIM-NORMAL-TRAFFIC-CHANGED-STIFFNESS-T01"
    }


def test_batch_jsonl_roundtrip(trial, fast_config: SimulationConfig, tmp_path: Path) -> None:
    path = write_batches_jsonl(trial, fast_config, tmp_path / "healthy_trial_1.jsonl")
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 5
    import json

    for line in lines:
        validate_batch_payload(json.loads(line))


def test_invalid_payload_rejected() -> None:
    with pytest.raises(ExportError):
        validate_batch_payload({"device_id": "x"})

    base = {
        "device_id": "SIM_PY_01",
        "sensor": "ADXL345_Sim",
        "session_id": "SIM-HEALTHY-T01",
        "sequence": 1,
        "timestamp": 0,
        "sampling_rate_hz": 500.0,
        "bridge_state": "HEALTHY",
        "source": "simulation",
        "sample_count": 1,
        "readings": [{"x": 0.0, "y": 0.0, "z": 0.0}],
    }
    validate_batch_payload(base)
    with pytest.raises(ExportError):
        validate_batch_payload({**base, "bridge_state": "BROKEN"})
    with pytest.raises(ExportError):
        validate_batch_payload({**base, "sample_count": 2})
    with pytest.raises(ExportError):
        validate_batch_payload({**base, "readings": [{"x": 0.0, "y": 0.0}]})


def test_dataset_groups_files_by_load_case(
    fast_config: SimulationConfig, tmp_path: Path
) -> None:
    import json

    scenarios = generate_dataset(fast_config)
    manifest = write_dataset(scenarios, fast_config, tmp_path)

    assert manifest["load_cases"] == ["no_traffic", "normal_traffic", "heavy_traffic"]
    assert manifest["damage_types"] == ["changed_stiffness"]
    n_expected = 2 * 3 * fast_config.dataset.trials
    assert len(manifest["files"]) == n_expected

    for load_case in manifest["load_cases"]:
        for condition in ("healthy", "changed_stiffness"):
            csv_path = tmp_path / "csv" / load_case / f"{condition}_trial_1.csv"
            jsonl_path = tmp_path / "batches" / load_case / f"{condition}_trial_1.jsonl"
            assert csv_path.is_file()
            assert jsonl_path.is_file()

    first_batch = json.loads(
        (tmp_path / "batches" / "heavy_traffic" / "changed_stiffness_trial_1.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert first_batch["session_id"] == "SIM-HEAVY-TRAFFIC-CHANGED-STIFFNESS-T01"
    assert first_batch["bridge_state"] == "CRITICAL_ANOMALY"
    validate_batch_payload(first_batch)


def test_dataset_damage_type_in_manifest_and_files(
    fast_config: SimulationConfig, tmp_path: Path
) -> None:
    data = fast_config.to_dict()
    data["damage"] = {"type": "crack"}
    config = SimulationConfig.from_dict(data)
    scenarios = generate_dataset(config, damage_type="crack")
    manifest = write_dataset(scenarios, config, tmp_path)

    assert manifest["damage_types"] == ["crack"]
    for entry in manifest["files"]:
        if entry["condition"] == "healthy":
            assert entry["damage_type"] == "none"
        else:
            assert entry["damage_type"] == "crack"
    # Folders still use the same filenames per load case; the damage type is in
    # the CSV column and session id, not the filename.
    csv_path = tmp_path / "csv" / "normal_traffic" / "changed_stiffness_trial_1.csv"
    assert csv_path.is_file()
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        assert "crack" in handle.read()
