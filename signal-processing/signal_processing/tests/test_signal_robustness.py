import numpy as np
import pandas as pd
import pytest

from errors import InsufficientDataError, InsufficientSignalError, InvalidDataError
from feature_extraction import extract_features
from fft_psd_analysis import calculate_fft, calculate_psd
from main import _analyze_record, analyze_file
from preprocessing import load_signal, required_sample_count


def write_signal_csv(path, timestamps, x=None, y=None, z=None):
    count = len(timestamps)
    if x is None:
        x = np.zeros(count)
    if y is None:
        y = np.zeros(count)
    if z is None:
        z = np.zeros(count)
    pd.DataFrame(
        {
            "timestamp": timestamps,
            "acceleration_x": x,
            "acceleration_y": y,
            "acceleration_z": z,
        }
    ).to_csv(path, index=False)
    return path


def test_zero_and_constant_signals_have_no_dominant_frequency():
    zero_signal = np.zeros(32)
    frequencies, amplitudes = calculate_fft(zero_signal, 100)
    psd_frequencies, power_density = calculate_psd(zero_signal, 100)

    assert np.isfinite(frequencies).all()
    assert np.all(amplitudes == 0)
    assert np.isfinite(psd_frequencies).all()
    assert np.all(power_density == 0)
    with pytest.raises(InsufficientSignalError):
        extract_features(zero_signal, 100, axis="x")
    with pytest.raises(InsufficientSignalError):
        extract_features(np.full(32, 7.5), 100, axis="x")


def test_configured_rms_floor_classifies_near_zero_signal_as_insufficient():
    sample_rate = 100.0
    time = np.arange(256) / sample_rate
    low_energy = 1e-12 * np.sin(2 * np.pi * 10 * time)

    with pytest.raises(InsufficientSignalError) as error:
        extract_features(
            low_energy,
            sample_rate,
            axis="y",
            minimum_signal_rms=1e-10,
        )

    assert error.value.signal_rms == pytest.approx(np.sqrt(np.mean(low_energy ** 2)))
    assert error.value.sample_count == len(time)


@pytest.mark.parametrize(
    "signal",
    [
        np.array([0.0, np.nan, 1.0]),
        np.array([0.0, np.inf, 1.0]),
        np.array([0.0, -np.inf, 1.0]),
    ],
)
def test_fft_psd_and_features_reject_non_finite_samples(signal):
    with pytest.raises(InvalidDataError):
        calculate_fft(signal, 100)
    with pytest.raises(InvalidDataError):
        calculate_psd(signal, 100)
    with pytest.raises(InvalidDataError):
        extract_features(signal, 100)


def test_invalid_sampling_rates_are_rejected():
    with pytest.raises(InvalidDataError):
        calculate_fft([0.0, 1.0], 0)
    with pytest.raises(InvalidDataError):
        calculate_psd([0.0, 1.0], np.inf)


def test_axis_selection_analyzes_the_requested_column(tmp_path):
    sample_rate = 128.0
    count = 512
    time = np.arange(count) / sample_rate
    path = write_signal_csv(
        tmp_path / "axes.csv",
        time,
        x=np.sin(2 * np.pi * 8 * time),
        y=np.sin(2 * np.pi * 12 * time),
        z=np.sin(2 * np.pi * 16 * time),
    )

    results = {
        axis: analyze_file(path, axis=axis)[3]["dominant_frequency_hz"]
        for axis in ("x", "y", "z")
    }

    assert results == {"x": pytest.approx(8), "y": pytest.approx(12), "z": pytest.approx(16)}


def test_selected_axis_is_in_processing_record_and_null_metrics_are_explicit(tmp_path):
    time = np.arange(128) / 128
    path = write_signal_csv(
        tmp_path / "physical_constant.csv",
        time,
        x=np.full(len(time), 3.0),
    )

    record = _analyze_record(path, "physical", None, axis="x")

    assert record["axis"] == "x"
    assert record["status"] == "INSUFFICIENT_SIGNAL"
    assert record["features"]["rms"] == pytest.approx(0.0)
    assert record["features"]["dominant_frequency_hz"] is None
    assert record["features"]["peak_magnitude"] is None
    assert record["features"]["band_power_5_20_hz"] is None


def test_timestamp_columns_and_values_are_validated(tmp_path):
    path = tmp_path / "missing-column.csv"
    pd.DataFrame({"acceleration_x": [0.0, 1.0]}).to_csv(path, index=False)
    with pytest.raises(InvalidDataError, match="timestamp"):
        load_signal(path)

    path = tmp_path / "missing-value.csv"
    write_signal_csv(path, [0.0, 0.01, np.nan])
    with pytest.raises(InvalidDataError, match="Timestamps"):
        load_signal(path)

    path = tmp_path / "non-increasing.csv"
    write_signal_csv(path, [0.0, 0.01, 0.01, 0.03])
    with pytest.raises(InvalidDataError, match="strictly increasing"):
        load_signal(path)

    path = tmp_path / "irregular.csv"
    write_signal_csv(path, [0.0, 0.01, 0.02, 0.034])
    with pytest.raises(InvalidDataError, match="irregular"):
        load_signal(path)


def test_sample_limits_are_derived_from_configured_constraints(tmp_path):
    assert required_sample_count(100) == 2
    assert required_sample_count(100, minimum_samples=25) == 25
    assert required_sample_count(100, minimum_duration_seconds=0.2) == 21
    assert required_sample_count(100, target_frequency_resolution_hz=5) == 20

    path = write_signal_csv(
        tmp_path / "short.csv",
        np.arange(20) / 100,
    )
    with pytest.raises(InsufficientDataError, match="21 are required"):
        load_signal(path, minimum_duration_seconds=0.2)
    with pytest.raises(InsufficientDataError, match="21 are required"):
        load_signal(path, minimum_samples=21)
    with pytest.raises(InsufficientDataError, match="25 are required"):
        load_signal(path, target_frequency_resolution_hz=4)


def test_insufficient_band_resolution_is_not_classified_as_invalid_data(tmp_path):
    sample_rate = 100.0
    time = np.arange(8) / sample_rate
    path = write_signal_csv(
        tmp_path / "short-window.csv",
        time,
        x=np.sin(2 * np.pi * 10 * time),
    )

    record = _analyze_record(path, "simulation", "changed_stiffness")

    assert record["status"] == "INSUFFICIENT_DATA"
    assert record["features"]["dominant_frequency_hz"] is None
    assert "Welch PSD frequency bins" in record["error"]


def test_unexpected_processing_exception_is_not_mislabeled_as_input(monkeypatch, caplog):
    import main

    def fail_unexpectedly(*_args, **_kwargs):
        raise RuntimeError("internal failure")

    monkeypatch.setattr(main, "analyze_file", fail_unexpectedly)
    record = _analyze_record("trial.csv", "simulation", "healthy")

    assert record["status"] == "PROCESSING_ERROR"
    assert "internal failure" in record["error"]
    assert any(
        getattr(log_record, "event", None) == "processing_error"
        for log_record in caplog.records
    )
