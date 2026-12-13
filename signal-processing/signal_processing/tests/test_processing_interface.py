import json

import numpy as np
import pandas as pd
import pytest

from baseline import build_healthy_baseline
from main import analyze_file
from processing_interface import (
    BatchAggregationError,
    BatchSegment,
    ProcessingInput,
    SignalProcessor,
    aggregate_contiguous_batches,
)


def samples_from_signal(signal, other_axes=None):
    other_axes = other_axes or {}
    return [
        {
            "x": float(value),
            "y": float(other_axes.get("y", np.zeros(len(signal)))[index]),
            "z": float(other_axes.get("z", np.zeros(len(signal)))[index]),
        }
        for index, value in enumerate(signal)
    ]


def valid_request(samples, **overrides):
    fields = {
        "samples": samples,
        "source": "simulation",
        "sampling_rate_hz": 128.0,
        "sampling_rate_validated": True,
        "axis": "x",
        "sensor_id": "sensor-a",
        "device_id": "device-a",
        "session_id": "session-a",
        "window_id": "window-a",
        "measurement_window_complete": True,
        "minimum_duration_seconds": 2.0,
    }
    fields.update(overrides)
    return ProcessingInput(**fields)


def segment(samples, **overrides):
    fields = {
        "samples": samples,
        "source": "simulation",
        "device_id": "device-a",
        "sensor_id": "sensor-a",
        "session_id": "session-a",
        "window_id": "window-a",
        "sampling_rate_hz": 50.0,
        "sampling_rate_validated": True,
        "batch_sequence": 1,
        "first_sample_sequence": 0,
        "last_sample_sequence": len(samples) - 1,
        "batch_id": "batch-1",
        "window_complete": False,
    }
    fields.update(overrides)
    return BatchSegment(**fields)


def test_structured_input_returns_features_spectra_and_explicit_baseline_state():
    sample_rate = 128.0
    time = np.arange(512) / sample_rate
    signal = np.sin(2 * np.pi * 10 * time)
    request = valid_request(samples_from_signal(signal))

    result = SignalProcessor().process(request)
    payload = result.to_dict()

    assert payload["status"] == "OK"
    assert payload["source"] == "simulation"
    assert payload["sensor_id"] == "sensor-a"
    assert payload["axis"] == "x"
    assert payload["sample_count"] == 512
    assert payload["features"]["dominant_frequency_hz"] == pytest.approx(10.0)
    assert payload["fft"]["frequencies_hz"]
    assert payload["psd"]["power_density"]
    assert payload["baseline_status"] == "BASELINE_UNAVAILABLE"
    assert payload["anomaly_result"] is None
    assert payload["sampling_rate_validated"] is True
    assert payload["analysis_requirements"]["minimum_duration_seconds"] == 2.0
    json.dumps(payload, allow_nan=False)


def test_five_sample_backend_batch_has_no_frequency_or_spectrum():
    request = valid_request(
        samples_from_signal(np.sin(2 * np.pi * 10 * np.arange(5) / 50)),
        sampling_rate_hz=50.0,
        minimum_duration_seconds=None,
        target_frequency_resolution_hz=10.0,
    )

    result = SignalProcessor().process(request).to_dict()

    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["features"] is None
    assert result["fft"] is None
    assert result["psd"] is None
    assert result["anomaly_result"] is None


def test_missing_or_unconfirmed_sampling_metadata_is_insufficient():
    samples = samples_from_signal(np.sin(2 * np.pi * 10 * np.arange(512) / 128))
    processor = SignalProcessor()

    missing_rate = processor.process(
        valid_request(samples, sampling_rate_hz=None)
    )
    unconfirmed_rate = processor.process(
        valid_request(samples, source="physical", sampling_rate_validated=False)
    )

    assert missing_rate.status == "INSUFFICIENT_DATA"
    assert "sampling_rate_hz" in missing_rate.errors[0]
    assert unconfirmed_rate.status == "INSUFFICIENT_DATA"
    assert unconfirmed_rate.fft is None


def test_invalid_source_is_rejected_without_processing():
    samples = samples_from_signal(np.sin(2 * np.pi * 10 * np.arange(512) / 128))

    result = SignalProcessor().process(
        valid_request(samples, source="hardware")
    )

    assert result.status == "INVALID_DATA"
    assert result.fft is None
    assert "simulation" in result.errors[0]


@pytest.mark.parametrize("source", ["simulation", "physical"])
def test_missing_baseline_does_not_create_an_anomaly_result(source):
    samples = samples_from_signal(np.sin(2 * np.pi * 10 * np.arange(512) / 128))

    result = SignalProcessor().process(
        valid_request(samples, source=source, sampling_rate_validated=True)
    )

    assert result.status == "OK"
    assert result.baseline_status == "BASELINE_UNAVAILABLE"
    assert result.anomaly_result is None


def test_matching_baseline_is_used_without_inventing_scores():
    sample_rate = 128.0
    time = np.arange(512) / sample_rate
    signal = np.sin(2 * np.pi * 10 * time)
    samples = samples_from_signal(signal)
    features = SignalProcessor().process(
        valid_request(samples)
    ).features
    baseline = build_healthy_baseline(
        [features, features],
        source="simulation",
        axis="x",
    )
    baseline.update(
        device_id="device-a",
        sensor_id="sensor-a",
    )

    result = SignalProcessor().process(
        valid_request(samples, baseline=baseline)
    )

    assert result.baseline_status == "AVAILABLE"
    assert result.anomaly_result["status"] == "NORMAL"
    assert "score" not in result.anomaly_result


def test_baseline_without_matching_sensor_identity_cannot_produce_anomaly():
    sample_rate = 128.0
    time = np.arange(512) / sample_rate
    signal = np.sin(2 * np.pi * 10 * time)
    samples = samples_from_signal(signal)
    features = SignalProcessor().process(valid_request(samples)).features
    baseline = build_healthy_baseline(
        [features, features],
        source="simulation",
        axis="x",
    )

    result = SignalProcessor().process(
        valid_request(samples, baseline=baseline)
    )

    assert result.status == "OK"
    assert result.baseline_status == "IDENTITY_MISMATCH"
    assert result.anomaly_result is None


def test_source_mismatched_baseline_never_produces_anomaly():
    sample_rate = 128.0
    time = np.arange(512) / sample_rate
    signal = np.sin(2 * np.pi * 10 * time)
    samples = samples_from_signal(signal)
    features = SignalProcessor().process(valid_request(samples)).features
    baseline = build_healthy_baseline(
        [features, features],
        source="physical",
        axis="x",
    )
    baseline.update(device_id="device-a", sensor_id="sensor-a")

    result = SignalProcessor().process(
        valid_request(samples, baseline=baseline)
    )

    assert result.status == "OK"
    assert result.baseline_status == "SOURCE_OR_AXIS_MISMATCH"
    assert result.anomaly_result is None


def test_structured_and_csv_inputs_produce_equivalent_features(tmp_path):
    sample_rate = 128.0
    time = np.arange(512) / sample_rate
    signal = 2.0 + np.sin(2 * np.pi * 10 * time)
    samples = samples_from_signal(signal)
    request = valid_request(samples)
    structured = SignalProcessor().process(request)

    csv_path = tmp_path / "equivalent.csv"
    pd.DataFrame(
        {
            "timestamp": time,
            "acceleration_x": signal,
            "acceleration_y": np.zeros(len(signal)),
            "acceleration_z": np.zeros(len(signal)),
        }
    ).to_csv(csv_path, index=False)
    _, _, _, csv_features = analyze_file(
        csv_path,
        axis="x",
        minimum_duration_seconds=2.0,
    )

    assert structured.status == "OK"
    for feature_name, expected in csv_features.items():
        assert structured.features[feature_name] == pytest.approx(expected)


def test_contiguous_compatible_batches_can_be_aggregated_explicitly():
    batch_size = 128
    sample_rate = 50.0
    complete_time = np.arange(batch_size * 2) / sample_rate
    complete_signal = np.sin(2 * np.pi * 10 * complete_time)
    complete_samples = samples_from_signal(complete_signal)
    first = segment(
        complete_samples[:batch_size],
        first_sample_sequence=0,
        last_sample_sequence=batch_size - 1,
    )
    second = segment(
        complete_samples[batch_size:],
        batch_sequence=2,
        first_sample_sequence=batch_size,
        last_sample_sequence=batch_size * 2 - 1,
        batch_id="batch-2",
        window_complete=True,
    )

    request = aggregate_contiguous_batches(
        [first, second],
        minimum_duration_seconds=2.0,
    )
    result = SignalProcessor().process(request)

    assert len(request.samples) == batch_size * 2
    assert request.metadata["batch_count"] == 2
    assert result.status == "OK"
    assert result.features["dominant_frequency_hz"] == pytest.approx(
        10.0,
        abs=sample_rate / len(complete_samples),
    )


@pytest.mark.parametrize(
    ("second_overrides", "error"),
    [
        ({"sensor_id": "sensor-b"}, "sensor_id"),
        ({"session_id": "session-b"}, "session_id"),
        ({"source": "physical"}, "data sources"),
        ({"sampling_rate_hz": 51.0}, "sampling rate"),
        ({"batch_sequence": 3}, "Batch sequence"),
        ({"first_sample_sequence": 20}, "Sample sequence"),
    ],
)
def test_incompatible_batches_are_rejected(second_overrides, error):
    first_samples = samples_from_signal(np.ones(10))
    first = segment(
        first_samples,
        first_sample_sequence=0,
        last_sample_sequence=9,
    )
    second_fields = {
        "batch_sequence": 2,
        "first_sample_sequence": 10,
        "last_sample_sequence": 19,
        "batch_id": "batch-2",
        "window_complete": True,
    }
    second_fields.update(second_overrides)
    second = segment(first_samples, **second_fields)

    with pytest.raises(BatchAggregationError, match=error):
        aggregate_contiguous_batches([first, second], minimum_duration_seconds=1.0)


def test_physical_frequency_requires_confirmed_sampling_rate():
    samples = samples_from_signal(np.sin(2 * np.pi * 10 * np.arange(512) / 128))

    result = SignalProcessor().process(
        valid_request(samples, source="physical", sampling_rate_validated=False)
    )

    assert result.status == "INSUFFICIENT_DATA"
    assert result.features is None
    assert result.fft is None
