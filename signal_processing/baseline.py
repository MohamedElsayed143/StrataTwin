import numpy as np

from anomaly_detection import determine_status


VALID_SOURCES = {"simulation", "physical"}

FEATURE_DEFINITIONS = {
    "dominant_frequency_hz": (
        "Frequency of the largest non-zero FFT amplitude component."
    ),
    "peak_magnitude": "Amplitude of the largest non-zero FFT component.",
    "rms": (
        "Root mean square of the DC-offset-removed signal; signal standard "
        "deviation was omitted because it is redundant after mean removal."
    ),
    "band_power_5_20_hz": (
        "Welch PSD integrated from 5 to 20 Hz; the band is illustrative."
    ),
}

BASELINE_CREATION_PARAMETERS = {
    "estimator": "arithmetic mean and sample standard deviation",
    "standard_deviation_ddof": 1,
    "minimum_healthy_trials": 2,
}


class BaselineSourceMismatch(ValueError):
    """Raised when a signal is compared to a baseline from another source."""


def build_healthy_baseline(
    feature_rows,
    source,
    axis="x",
    training_trials=None,
    validation_strategy="not_applicable",
    creation_parameters=None,
):
    """Build a source-tagged baseline from healthy training feature rows."""
    if source not in VALID_SOURCES:
        raise ValueError(f"source must be one of {sorted(VALID_SOURCES)}")
    if axis not in ("x", "y", "z"):
        raise ValueError("axis must be one of x, y, or z.")
    if len(feature_rows) < BASELINE_CREATION_PARAMETERS["minimum_healthy_trials"]:
        raise ValueError("At least two healthy trials are required for a baseline.")

    feature_names = tuple(feature_rows[0].keys())
    if not feature_names:
        raise ValueError("Feature rows must contain at least one feature.")

    values_by_feature = {}
    for row_index, row in enumerate(feature_rows):
        if tuple(row.keys()) != feature_names:
            if set(row.keys()) != set(feature_names):
                raise ValueError("All baseline trials must contain the same features.")
        for feature_name in feature_names:
            value = float(row[feature_name])
            if not np.isfinite(value):
                raise ValueError(
                    f"Feature {feature_name!r} in trial {row_index} is not finite."
                )
            values_by_feature.setdefault(feature_name, []).append(value)

    statistics = {
        feature_name: {
            "mean": float(np.mean(values)),
            "std": float(np.std(values, ddof=1)),
        }
        for feature_name, values in values_by_feature.items()
    }

    return {
        "source": source,
        "axis": axis,
        "healthy_trial_count": len(feature_rows),
        "training_trials": list(training_trials or []),
        "feature_definitions": {
            name: FEATURE_DEFINITIONS.get(name, "No feature description registered.")
            for name in feature_names
        },
        "creation_parameters": {
            **BASELINE_CREATION_PARAMETERS,
            **(creation_parameters or {}),
        },
        "validation_strategy": validation_strategy,
        "features": statistics,
    }


def compare_with_baseline(features, baseline, source, axis="x", z_threshold=3.0):
    baseline_source = baseline.get("source")
    if source not in VALID_SOURCES:
        raise ValueError(f"source must be one of {sorted(VALID_SOURCES)}")
    if baseline_source != source:
        raise BaselineSourceMismatch(
            f"Cannot compare {source!r} data with a {baseline_source!r} baseline."
        )
    if baseline.get("axis") != axis:
        raise BaselineSourceMismatch(
            f"Cannot compare {axis!r}-axis data with a "
            f"{baseline.get('axis')!r}-axis baseline."
        )
    if z_threshold <= 0 or not np.isfinite(z_threshold):
        raise ValueError("z_threshold must be positive and finite.")

    baseline_features = baseline["features"]
    missing_features = set(features) - set(baseline_features)
    if missing_features:
        raise ValueError(
            f"Baseline is missing features: {sorted(missing_features)}"
        )

    comparisons = {}
    flagged = []

    for key, raw_value in features.items():
        value = float(raw_value)
        if not np.isfinite(value):
            raise ValueError(f"Feature {key!r} must be finite.")
        mean = baseline_features[key]["mean"]
        std = baseline_features[key]["std"]

        if std <= 1e-9:
            is_outside = not np.isclose(value, mean, atol=1e-6, rtol=0)
            z_score = None
        else:
            z_score = abs((value - mean) / std)
            is_outside = z_score > z_threshold

        comparisons[key] = {
            "value": value,
            "baseline_mean": mean,
            "baseline_std": std,
            "absolute_z_score": (
                float(z_score) if z_score is not None else None
            ),
            "outside_3_sigma_rule": bool(is_outside),
        }

        if is_outside:
            flagged.append(key)

    return comparisons, flagged


def evaluate_features(features, source, baseline, axis="x", z_threshold=3.0):
    """Return a detector outcome without substituting another source baseline."""
    if baseline is None:
        return {
            "status": "BASELINE_UNAVAILABLE",
            "baseline_source": None,
            "baseline_comparison": {},
            "flagged_features": [],
        }

    comparisons, flagged = compare_with_baseline(
        features,
        baseline,
        source=source,
        axis=axis,
        z_threshold=z_threshold,
    )
    return {
        "status": determine_status(flagged),
        "baseline_source": baseline["source"],
        "baseline_comparison": comparisons,
        "flagged_features": flagged,
    }


def leave_one_out_validation(
    feature_rows,
    trial_names,
    source,
    axis="x",
    z_threshold=3.0,
):
    """Evaluate each healthy trial using a baseline that excludes that trial."""
    if len(feature_rows) != len(trial_names):
        raise ValueError("Each healthy feature row must have one trial name.")
    if len(feature_rows) < 3:
        return []

    folds = []
    for held_out_index, held_out_features in enumerate(feature_rows):
        training_rows = [
            row for index, row in enumerate(feature_rows)
            if index != held_out_index
        ]
        training_trials = [
            name for index, name in enumerate(trial_names)
            if index != held_out_index
        ]
        baseline = build_healthy_baseline(
            training_rows,
            source=source,
            axis=axis,
            training_trials=training_trials,
            validation_strategy="leave_one_out",
            creation_parameters={"z_threshold": z_threshold},
        )
        outcome = evaluate_features(
            held_out_features,
            source=source,
            baseline=baseline,
            axis=axis,
            z_threshold=z_threshold,
        )
        folds.append({
            "validation_trial": trial_names[held_out_index],
            "training_trials": training_trials,
            "training_trial_count": len(training_trials),
            "baseline": baseline,
            **outcome,
        })
    return folds
