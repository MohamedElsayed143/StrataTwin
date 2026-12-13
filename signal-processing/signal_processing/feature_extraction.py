import math

import numpy as np

from errors import (
    InsufficientDataError,
    InsufficientSignalError,
    InvalidDataError,
)
from fft_psd_analysis import calculate_fft, calculate_psd


FEATURE_DEFINITIONS = {
    "dominant_frequency_hz": (
        "Frequency of the largest non-zero FFT amplitude component."
    ),
    "peak_magnitude": "Amplitude of the largest non-zero FFT component.",
    "rms": "Root mean square of the DC-offset-removed signal.",
    "band_power_5_20_hz": (
        "Welch PSD integrated over 5–20 Hz; this example band is not calibrated."
    ),
}


def _validate_minimum_signal_rms(minimum_signal_rms):
    if minimum_signal_rms is None:
        return None
    if isinstance(minimum_signal_rms, bool) or not isinstance(
        minimum_signal_rms,
        (int, float, np.number),
    ):
        raise ValueError("minimum_signal_rms must be a non-negative finite number.")
    value = float(minimum_signal_rms)
    if not math.isfinite(value) or value < 0:
        raise ValueError("minimum_signal_rms must be a non-negative finite number.")
    return value


def extract_features(signal, fs, axis="x", minimum_signal_rms=None):
    """Extract features from one axis after DC removal.

    The optional RMS floor must come from an agreed measurement scale/noise
    floor. Without it, only exact or floating-point-level zero energy is
    classified as insufficient; no physical-unit threshold is invented.
    """
    try:
        signal = np.asarray(signal, dtype=float)
    except (TypeError, ValueError) as exc:
        raise InvalidDataError("Signal must contain numeric values.") from exc

    if signal.ndim != 1:
        raise InvalidDataError("Signal must be a one-dimensional array.")
    if signal.size < 2:
        raise InsufficientDataError("At least two samples are required.")
    if not np.isfinite(signal).all():
        raise InvalidDataError("Signal contains missing or non-finite values.")
    if isinstance(fs, bool) or not isinstance(fs, (int, float, np.number)):
        raise InvalidDataError("Sampling frequency must be numeric.")
    if not math.isfinite(float(fs)) or fs <= 0:
        raise InvalidDataError("Sampling frequency must be positive and finite.")
    if axis not in ("x", "y", "z"):
        raise InvalidDataError("axis must be one of x, y, or z.")

    configured_floor = _validate_minimum_signal_rms(minimum_signal_rms)
    centered_signal = signal - np.mean(signal)
    if not np.isfinite(centered_signal).all():
        raise InvalidDataError("DC offset removal produced non-finite samples.")

    signal_rms = float(np.sqrt(np.mean(np.square(centered_signal))))
    numerical_floor = (
        np.finfo(float).eps * float(np.max(np.abs(signal)))
    )
    effective_floor = numerical_floor
    if configured_floor is not None:
        effective_floor = max(effective_floor, configured_floor)

    if signal_rms <= effective_floor:
        raise InsufficientSignalError(
            "Signal has no oscillatory energy above the configured/numerical "
            "quality floor.",
            signal_rms=signal_rms,
            sample_count=len(signal),
            sampling_rate_hz=float(fs),
        )

    frequencies, amplitudes = calculate_fft(centered_signal, fs)
    dominant_index = 1 + int(np.argmax(amplitudes[1:]))
    dominant_frequency = float(frequencies[dominant_index])
    peak_magnitude = float(amplitudes[dominant_index])

    psd_frequencies, power_density = calculate_psd(centered_signal, fs)
    band = (psd_frequencies >= 5.0) & (psd_frequencies <= 20.0)
    if np.sum(band) < 2:
        raise InsufficientDataError(
            "Not enough Welch PSD frequency bins in the 5–20 Hz band. "
            "Increase measurement duration or adjust the analysis constraints."
        )
    band_frequencies = psd_frequencies[band]
    band_density = power_density[band]
    band_power = float(
        np.sum(
            (band_density[:-1] + band_density[1:])
            * np.diff(band_frequencies)
            / 2.0
        )
    )

    return {
        "dominant_frequency_hz": dominant_frequency,
        "peak_magnitude": peak_magnitude,
        "rms": signal_rms,
        "band_power_5_20_hz": band_power,
    }
