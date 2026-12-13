from pathlib import Path
import numpy as np
import pandas as pd

def generate_trial(output_path, condition="healthy", trial=1, fs=500, duration=10, seed=None):
    """Generate illustrative virtual vibration data (not real sensor measurements)."""
    rng = np.random.default_rng(seed)
    t = np.arange(0, duration, 1 / fs)

    # Illustrative assumption: stiffness change shifts the dominant frequency.
    frequency = 10.0 if condition == "healthy" else 8.5
    amplitude = 1.0
    noise_level = 0.08

    signal = amplitude * np.sin(2 * np.pi * frequency * t)
    signal += 0.25 * np.sin(2 * np.pi * (2 * frequency) * t)
    signal += rng.normal(0, noise_level, size=len(t))

    df = pd.DataFrame({
        "timestamp": t,
        "acceleration_x": signal,
        "acceleration_y": 0.15 * np.sin(2 * np.pi * frequency * t + 0.4)
                          + rng.normal(0, noise_level, size=len(t)),
        "acceleration_z": 0.10 * np.sin(2 * np.pi * frequency * t + 0.8)
                          + rng.normal(0, noise_level, size=len(t)),
        "condition": condition,
        "trial": trial
    })
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

def generate_dataset():
    base = Path(__file__).parent / "data"
    for condition in ("healthy", "changed_stiffness"):
        for trial in range(1, 6):
            path = base / f"{condition}_trial_{trial}.csv"
            generate_trial(path, condition, trial, seed=100 + trial +
                           (0 if condition == "healthy" else 20))
    print("Generated 10 illustrative virtual trials in data/")

if __name__ == "__main__":
    generate_dataset()
