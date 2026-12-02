import math

import numpy as np
import pandas as pd

from errors import InsufficientDataError, InvalidDataError


AXIS_COLUMNS = {
    "x": "acceleration_x",
    "y": "acceleration_y",
    "z": "acceleration_z",
}


def _positive_finite_setting(value, name):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a positive finite number.")
    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a positive finite number.") from exc
    if not math.isfinite(numeric_value) or numeric_value <= 0:
        raise ValueError(f"{name} must be a positive finite number.")
    return numeric_value


def required_sample_count(
    sampling_rate_hz,
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
):
    """Derive a count from optional operator constraints, not a validated default."""
    required = 2
    if minimum_samples is not None:
        if isinstance(minimum_samples, bool) or not isinstance(minimum_samples, int):
            raise ValueError("minimum_samples must be an integer.")
        if minimum_samples < 2:
            raise ValueError("minimum_samples must be at least 2.")
        required = max(required, minimum_samples)

    duration = _positive_finite_setting(
        minimum_duration_seconds,
        "minimum_duration_seconds",
    )
    if duration is not None:
        required = max(required, math.ceil(duration * sampling_rate_hz) + 1)

    resolution = _positive_finite_setting(
        target_frequency_resolution_hz,
        "target_frequency_resolution_hz",
    )
    if resolution is not None:
        required = max(required, math.ceil(sampling_rate_hz / resolution))
    return required


def load_signal(
    csv_path,
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    sampling_interval_rtol=0.01,
    sampling_interval_atol=1e-9,
):
    """Load a single axis and validate finite, increasing, near-uniform timestamps.

    Timestamp units are assumed to be seconds, as required by the existing CSV
    contract. With no operator limits, two samples are only the mathematical
    minimum for FFT input; they are not a scientifically validated measurement
    duration or resolution for bridge monitoring.
    """
    if axis in AXIS_COLUMNS:
        axis_name = axis
        axis_column = AXIS_COLUMNS[axis]
    elif axis in AXIS_COLUMNS.values():
        axis_column = axis
        axis_name = axis.removeprefix("acceleration_")
    else:
        raise InvalidDataError("axis must be one of x, y, or z.")

    if isinstance(sampling_interval_rtol, bool) or not math.isfinite(
        sampling_interval_rtol
    ) or sampling_interval_rtol < 0:
        raise ValueError("sampling_interval_rtol must be finite and non-negative.")
    if isinstance(sampling_interval_atol, bool) or not math.isfinite(
        sampling_interval_atol
    ) or sampling_interval_atol < 0:
        raise ValueError("sampling_interval_atol must be finite and non-negative.")

    try:
        dataframe = pd.read_csv(csv_path)
    except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise InvalidDataError(f"Could not read CSV input: {exc}") from exc

    required_columns = {"timestamp", axis_column}
    missing_columns = required_columns - set(dataframe.columns)
    if missing_columns:
        raise InvalidDataError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    timestamps = pd.to_numeric(
        dataframe["timestamp"],
        errors="coerce",
    ).to_numpy(dtype=float)
    signal = pd.to_numeric(
        dataframe[axis_column],
        errors="coerce",
    ).to_numpy(dtype=float)

    if timestamps.ndim != 1 or signal.ndim != 1 or len(timestamps) != len(signal):
        raise InvalidDataError("Timestamp and signal columns must be one-dimensional and aligned.")
    if not np.isfinite(timestamps).all():
        raise InvalidDataError("Timestamps contain missing or non-finite values.")
    if not np.isfinite(signal).all():
        raise InvalidDataError(
            f"{axis_column} contains missing or non-finite values."
        )
    if len(timestamps) < 2:
        raise InsufficientDataError(
            "At least two timestamped samples are required for frequency analysis."
        )

    intervals = np.diff(timestamps)
    if np.any(intervals <= 0):
        raise InvalidDataError("Timestamps must be strictly increasing.")

    median_interval = float(np.median(intervals))
    if not np.allclose(
        intervals,
        median_interval,
        rtol=sampling_interval_rtol,
        atol=sampling_interval_atol,
    ):
        raise InvalidDataError(
            "Sampling intervals are irregular beyond the configured tolerance."
        )

    sampling_rate_hz = 1.0 / median_interval
    if not math.isfinite(sampling_rate_hz) or sampling_rate_hz <= 0:
        raise InvalidDataError("Could not derive a finite positive sampling rate.")

    minimum_count = required_sample_count(
        sampling_rate_hz,
        minimum_samples=minimum_samples,
        minimum_duration_seconds=minimum_duration_seconds,
        target_frequency_resolution_hz=target_frequency_resolution_hz,
    )
    if len(timestamps) < minimum_count:
        raise InsufficientDataError(
            f"Received {len(timestamps)} samples; {minimum_count} are required "
            "by the configured sample, duration, and frequency-resolution limits."
        )

    return timestamps, signal, sampling_rate_hz


def remove_dc_offset(signal):
    try:
        signal = np.asarray(signal, dtype=float)
    except (TypeError, ValueError) as exc:
        raise InvalidDataError("Signal must contain numeric values.") from exc
    if signal.ndim != 1 or signal.size == 0:
        raise InvalidDataError("Signal must be a non-empty one-dimensional array.")
    if not np.isfinite(signal).all():
        raise InvalidDataError("Signal contains missing or non-finite values.")
    return signal - np.mean(signal)


def preprocess_signal(signal):
    """Minimal preprocessing: remove the mean (DC offset)."""
    return remove_dc_offset(signal)
