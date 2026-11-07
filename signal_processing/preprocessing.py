import numpy as np
import pandas as pd

def load_signal(csv_path, axis="acceleration_x"):
    df = pd.read_csv(csv_path)
    required = {"timestamp", axis}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    time = pd.to_numeric(df["timestamp"], errors="coerce").to_numpy()
    signal = pd.to_numeric(df[axis], errors="coerce").to_numpy()

    if len(time) < 16:
        raise ValueError("Not enough samples for signal analysis.")
    if not np.isfinite(time).all() or not np.isfinite(signal).all():
        raise ValueError("Timestamp or signal contains missing/non-numeric values.")
    dt = np.diff(time)
    if np.any(dt <= 0):
        raise ValueError("Timestamps must be strictly increasing.")
    median_dt = float(np.median(dt))
    if not np.allclose(dt, median_dt, rtol=0.01, atol=1e-9):
        raise ValueError("Sampling is not sufficiently uniform for this FFT pipeline.")

    fs = 1.0 / median_dt
    return time, signal, fs

def remove_dc_offset(signal):
    signal = np.asarray(signal, dtype=float)
    return signal - np.mean(signal)

def preprocess_signal(signal):
    """Minimal preprocessing: remove the mean (DC offset)."""
    return remove_dc_offset(signal)
