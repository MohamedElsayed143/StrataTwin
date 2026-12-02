import math

import numpy as np
from scipy.signal import welch

from errors import InsufficientDataError, InvalidDataError


def _validated_signal_and_rate(signal, fs):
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
    return signal, float(fs)


def calculate_fft(signal, fs):
    signal, fs = _validated_signal_and_rate(signal, fs)
    n = len(signal)
    window = np.hanning(n)
    window_sum = float(np.sum(window))
    if window_sum <= 0:
        # A two-point Hann window is all zero; use the unwindowed transform.
        window = np.ones(n)
        window_sum = float(n)

    spectrum = np.fft.rfft(signal * window)
    frequencies = np.fft.rfftfreq(n, d=1.0 / fs)
    amplitude = np.abs(spectrum) / window_sum

    if n % 2 == 0:
        amplitude[1:-1] *= 2.0
    else:
        amplitude[1:] *= 2.0

    return frequencies, amplitude


def calculate_psd(signal, fs):
    signal, fs = _validated_signal_and_rate(signal, fs)
    frequencies, power_density = welch(
        signal,
        fs=fs,
        nperseg=min(1024, len(signal)),
    )
    return frequencies, power_density
