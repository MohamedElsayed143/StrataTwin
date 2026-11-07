
import numpy as np
from scipy.signal import welch


def calculate_fft(signal, fs):
    signal = np.asarray(signal, dtype=float)

    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")

    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")

    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")

    n = len(signal)
    window = np.hanning(n)

    windowed = signal * window
    spectrum = np.fft.rfft(windowed)
    frequencies = np.fft.rfftfreq(n, d=1.0 / fs)

    amplitude = np.abs(spectrum) / np.sum(window)

    # Convert to a one-sided amplitude spectrum.
    if n % 2 == 0:
        amplitude[1:-1] *= 2.0
    else:
        amplitude[1:] *= 2.0

    return frequencies, amplitude


def calculate_psd(signal, fs):
    signal = np.asarray(signal, dtype=float)

    if signal.ndim != 1 or len(signal) < 2:
        raise ValueError("Signal must be a one-dimensional array with at least 2 samples.")

    if not np.isfinite(signal).all():
        raise ValueError("Signal contains invalid values.")

    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")

    frequencies, power_density = welch(
        signal,
        fs=fs,
        nperseg=min(1024, len(signal))
    )

    return frequencies, power_density
