
import numpy as np
from fft_psd_analysis import calculate_fft, calculate_psd


def extract_features(signal, fs):
    signal = np.asarray(signal, dtype=float)

    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")

    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")

    frequencies, amplitudes = calculate_fft(signal, fs)

    # Ignore the zero-frequency component.
    if len(frequencies) > 1:
        dominant_index = 1 + int(np.argmax(amplitudes[1:]))
        dominant_frequency = float(frequencies[dominant_index])
        peak_magnitude = float(amplitudes[dominant_index])
    else:
        raise ValueError("Not enough frequency bins to identify dominant frequency.")

    psd_f, psd = calculate_psd(signal, fs)

    # Calculate power within the 5-20 Hz frequency band.
    band = (psd_f >= 5.0) & (psd_f <= 20.0)

    if np.sum(band) >= 2:
        band_power = float(np.trapezoid(psd[band], psd_f[band]))
    else:
        raise ValueError(
            "Not enough PSD frequency bins in the 5-20 Hz band."
        )

    return {
        "dominant_frequency_hz": dominant_frequency,
        "peak_magnitude": peak_magnitude,
        "rms": float(np.sqrt(np.mean(signal ** 2))),
        "band_power_5_20_hz": band_power,
        "signal_std": float(np.std(signal))
    }
