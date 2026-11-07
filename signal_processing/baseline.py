import numpy as np

def build_healthy_baseline(feature_rows):
    """Build mean and standard deviation for each feature from healthy trials."""
    if len(feature_rows) < 2:
        raise ValueError("At least two healthy trials are recommended for a baseline.")
    keys = feature_rows[0].keys()
    baseline = {}
    for key in keys:
        values = np.array([row[key] for row in feature_rows], dtype=float)
        baseline[key] = {
            "mean": float(np.mean(values)),
            "std": float(np.std(values, ddof=1))
        }
    return baseline


def compare_with_baseline(features, baseline, z_threshold=3.0):
    comparisons = {}
    flagged = []

    for key, value in features.items():
        mean = baseline[key]["mean"]
        std = baseline[key]["std"]

        if std <= 1e-9:
            # Handle a zero or near-zero baseline variation.
            is_outside = not np.isclose(value, mean, atol=1e-6, rtol=0)
            z_score = None
        else:
            z_score = abs((value - mean) / std)
            is_outside = z_score > z_threshold

        comparisons[key] = {
            "value": float(value),
            "baseline_mean": mean,
            "baseline_std": std,
            "absolute_z_score": (
                float(z_score) if z_score is not None else None
            ),
            "outside_3_sigma_rule": bool(is_outside)
        }

        if is_outside:
            flagged.append(key)

    return comparisons, flagged
