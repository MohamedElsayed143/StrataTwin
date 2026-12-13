"""Feature extraction mirroring Pair 2's signal-processing pipeline.

Pair 2's ``signal_processing`` package computes these features from a single
axis.  Keeping an identical implementation here lets the simulation verify that
its datasets are actually distinguishable under the pipeline that will consume
them, without importing Pair 2's code (which lives on a separate branch).
"""

from __future__ import annotations

import numpy as np
from scipy.signal import welch


DEFAULT_BAND_HZ = (5.0, 20.0)


def calculate_fft(signal: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    signal = np.asarray(signal, dtype=float)
    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")
    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")

    n = len(signal)
    window = np.hanning(n)
    spectrum = np.fft.rfft(signal * window)
    frequencies = np.fft.rfftfreq(n, d=1.0 / fs)
    amplitude = np.abs(spectrum) / np.sum(window)

    if n % 2 == 0:
        amplitude[1:-1] *= 2.0
    else:
        amplitude[1:] *= 2.0

    return frequencies, amplitude


def calculate_psd(signal: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    signal = np.asarray(signal, dtype=float)
    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")
    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")

    return welch(signal, fs=fs, nperseg=min(1024, len(signal)))


def extract_features(
    signal: np.ndarray,
    fs: float,
    band_hz: tuple[float, float] = DEFAULT_BAND_HZ,
) -> dict[str, float]:
    """Return the same feature set as Pair 2's ``extract_features``."""

    signal = np.asarray(signal, dtype=float)
    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")
    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")

    frequencies, amplitudes = calculate_fft(signal, fs)
    if len(frequencies) <= 1:
        raise ValueError("Not enough frequency bins to identify dominant frequency.")

    dominant_index = 1 + int(np.argmax(amplitudes[1:]))
    dominant_frequency = float(frequencies[dominant_index])
    peak_magnitude = float(amplitudes[dominant_index])

    psd_f, psd = calculate_psd(signal, fs)
    low, high = band_hz
    band = (psd_f >= low) & (psd_f <= high)
    if np.sum(band) >= 2:
        band_power = float(np.trapezoid(psd[band], psd_f[band]))
    else:
        raise ValueError(
            f"Not enough PSD frequency bins in the {low}-{high} Hz band."
        )

    return {
        "dominant_frequency_hz": dominant_frequency,
        "peak_magnitude": peak_magnitude,
        "rms": float(np.sqrt(np.mean(signal ** 2))),
        "band_power_5_20_hz": band_power,
        "signal_std": float(np.std(signal)),
    }
