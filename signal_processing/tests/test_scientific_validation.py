import numpy as np
import pandas as pd
import pytest
from scipy.integrate import trapezoid

from errors import InsufficientDataError, InvalidDataError
from feature_extraction import extract_features
from fft_psd_analysis import calculate_fft, calculate_psd
from main import _analyze_record
from preprocessing import load_signal, remove_dc_offset


def write_csv(path, timestamps, signal):
    pd.DataFrame(
        {
            "timestamp": timestamps,
            "acceleration_x": signal,
        }
    ).to_csv(path, index=False)
    return path


def test_sinusoid_with_known_frequency_has_valid_fft_and_psd():
    sample_rate = 128.0
    frequency_hz = 12.0
    time = np.arange(1024) / sample_rate
    signal = np.sin(2 * np.pi * frequency_hz * time)

    frequencies, amplitudes = calculate_fft(signal, sample_rate)
    psd_frequencies, power_density = calculate_psd(signal, sample_rate)
    features = extract_features(signal, sample_rate, axis="x")

    assert frequencies[np.argmax(amplitudes[1:]) + 1] == pytest.approx(
        frequency_hz,
        abs=sample_rate / len(signal),
    )
    assert features["dominant_frequency_hz"] == pytest.approx(
        frequency_hz,
        abs=sample_rate / len(signal),
    )
    assert np.isfinite(psd_frequencies).all()
    assert np.isfinite(power_density).all()
    assert np.all(power_density >= 0)
    assert np.all(np.diff(psd_frequencies) > 0)
    assert psd_frequencies[np.argmax(power_density)] == pytest.approx(
        frequency_hz,
        abs=sample_rate / min(1024, len(signal)),
    )


def test_noisy_signal_band_power_matches_documented_welch_integral():
    sample_rate = 256.0
    frequency_hz = 18.25
    time = np.arange(4096) / sample_rate
    rng = np.random.default_rng(2026)
    signal = (
        4.0
        + 0.8 * np.sin(2 * np.pi * frequency_hz * time)
        + rng.normal(0.0, 0.05, size=len(time))
    )
    centered = remove_dc_offset(signal)

    features = extract_features(signal, sample_rate, axis="z")
    psd_frequencies, power_density = calculate_psd(centered, sample_rate)
    in_band = (psd_frequencies >= 5.0) & (psd_frequencies <= 20.0)
    expected_band_power = trapezoid(
        power_density[in_band],
        psd_frequencies[in_band],
    )

    assert features["dominant_frequency_hz"] == pytest.approx(
        frequency_hz,
        abs=sample_rate / len(signal),
    )
    assert features["band_power_5_20_hz"] == pytest.approx(expected_band_power)


def test_dc_removal_centers_signal_without_changing_ac_component():
    signal = np.array([98.0, 100.0, 102.0, 100.0])

    centered = remove_dc_offset(signal)

    assert np.mean(centered) == pytest.approx(0.0, abs=1e-12)
    assert centered.tolist() == pytest.approx([-2.0, 0.0, 2.0, 0.0])


def test_empty_arrays_and_header_only_csv_are_insufficient(tmp_path):
    with pytest.raises(InsufficientDataError):
        calculate_fft([], 100)
    with pytest.raises(InsufficientDataError):
        extract_features([], 100)

    path = write_csv(tmp_path / "empty-rows.csv", [], [])
    with pytest.raises(InsufficientDataError):
        load_signal(path)


def test_empty_csv_file_and_missing_selected_axis_are_invalid(tmp_path):
    empty_file = tmp_path / "empty-file.csv"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_signal(empty_file)

    missing_axis = tmp_path / "missing-axis.csv"
    pd.DataFrame({"timestamp": [0.0, 0.01]}).to_csv(missing_axis, index=False)
    with pytest.raises(InvalidDataError, match="acceleration_x"):
        load_signal(missing_axis)


@pytest.mark.parametrize(
    "values",
    [
        ["bad", "1.0", "2.0"],
        [0.0, np.nan, 2.0],
        [0.0, np.inf, 2.0],
        [0.0, -np.inf, 2.0],
    ],
)
def test_non_numeric_and_non_finite_samples_are_invalid(tmp_path, values):
    path = write_csv(
        tmp_path / "invalid-signal.csv",
        [0.0, 0.01, 0.02],
        values,
    )

    with pytest.raises(InvalidDataError, match="acceleration_x"):
        load_signal(path)


@pytest.mark.parametrize(
    ("timestamps", "message"),
    [
        ([0.0, 0.01, 0.01, 0.03], "strictly increasing"),
        ([0.0, 0.02, 0.01, 0.03], "strictly increasing"),
        ([0.0, 0.01, 0.02, 0.034], "irregular"),
    ],
)
def test_duplicate_decreasing_and_irregular_timestamps_are_invalid(
    tmp_path,
    timestamps,
    message,
):
    path = write_csv(
        tmp_path / "invalid-timestamps.csv",
        timestamps,
        np.arange(len(timestamps), dtype=float),
    )

    with pytest.raises(InvalidDataError, match=message):
        load_signal(path)


def test_invalid_input_and_insufficient_sample_count_map_to_distinct_statuses(
    tmp_path,
):
    invalid_path = tmp_path / "invalid.csv"
    pd.DataFrame({"timestamp": [0.0, 0.01]}).to_csv(invalid_path, index=False)
    invalid_record = _analyze_record(invalid_path, "simulation", "healthy")

    short_path = write_csv(tmp_path / "one-sample.csv", [0.0], [1.0])
    insufficient_record = _analyze_record(short_path, "simulation", "healthy")

    assert invalid_record["status"] == "INVALID_DATA"
    assert insufficient_record["status"] == "INSUFFICIENT_DATA"
