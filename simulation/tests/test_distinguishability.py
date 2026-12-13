from __future__ import annotations

import numpy as np

from stratatwin_sim.config import SimulationConfig
from stratatwin_sim.features import extract_features
from stratatwin_sim.sensitivity import run_sweep
from stratatwin_sim.scenarios import generate_dataset


def _baseline(feature_rows: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    baseline = {}
    for key in feature_rows[0]:
        values = np.array([row[key] for row in feature_rows], dtype=float)
        baseline[key] = {"mean": float(np.mean(values)), "std": float(np.std(values, ddof=1))}
    return baseline


def _flag(features: dict[str, float], baseline: dict[str, dict[str, float]]) -> list[str]:
    flagged = []
    for key, value in features.items():
        mean = baseline[key]["mean"]
        std = baseline[key]["std"]
        if std <= 1e-9:
            outside = not np.isclose(value, mean, atol=1e-6, rtol=0)
        else:
            outside = abs((value - mean) / std) > 3.0
        if outside:
            flagged.append(key)
    return flagged


def test_every_load_case_is_separable_with_its_own_baseline(
    fast_config: SimulationConfig,
) -> None:
    # Use the default 10 s acquisition window so the FFT bin is 0.1 Hz.  The
    # 5 s fast fixture is fine for contract tests but too coarse to judge a
    # ~1 Hz damage shift reliably with only three trials.
    data = fast_config.to_dict()
    data["acquisition"]["duration_s"] = 10.0
    data["dataset"]["trials"] = 5
    config = SimulationConfig.from_dict(data)
    scenarios = generate_dataset(config)
    axis = config.acquisition.primary_axis
    fs = config.acquisition.sampling_rate_hz

    for load_case in [case.name for case in config.load_cases]:
        healthy_trials = scenarios["healthy"][load_case].trials
        changed_trials = scenarios["changed_stiffness"][load_case].trials
        healthy_features = [
            extract_features(trial.axes[axis], fs) for trial in healthy_trials
        ]
        baseline = _baseline(healthy_features)

        healthy_dominant = [row["dominant_frequency_hz"] for row in healthy_features]
        changed_features = [
            extract_features(trial.axes[axis], fs) for trial in changed_trials
        ]
        changed_dominant = [row["dominant_frequency_hz"] for row in changed_features]

        assert np.mean(changed_dominant) < np.mean(healthy_dominant) - 0.5

        for features in healthy_features:
            assert _flag(features, baseline) == [], load_case
        for features in changed_features:
            assert "dominant_frequency_hz" in _flag(features, baseline), load_case


def test_load_cases_preserve_amplitude_ordering(fast_config: SimulationConfig) -> None:
    scenarios = generate_dataset(fast_config)
    axis = fast_config.acquisition.primary_axis
    fs = fast_config.acquisition.sampling_rate_hz

    rms_by_case = {}
    for load_case in ("no_traffic", "normal_traffic", "heavy_traffic"):
        values = [
            extract_features(trial.axes[axis], fs)["rms"]
            for trial in scenarios["healthy"][load_case].trials
        ]
        rms_by_case[load_case] = float(np.mean(values))

    assert rms_by_case["no_traffic"] < rms_by_case["normal_traffic"]
    assert rms_by_case["normal_traffic"] < rms_by_case["heavy_traffic"]


def test_traffic_mass_lowers_frequency_even_when_healthy(
    fast_config: SimulationConfig,
) -> None:
    """The confound that makes a per-load-case baseline necessary."""

    scenarios = generate_dataset(fast_config)
    f_no = scenarios["healthy"]["no_traffic"].model.natural_frequencies_hz[0]
    f_normal = scenarios["healthy"]["normal_traffic"].model.natural_frequencies_hz[0]
    f_heavy = scenarios["healthy"]["heavy_traffic"].model.natural_frequencies_hz[0]

    assert f_no > f_normal > f_heavy
    # Heavy traffic alone can push a healthy frequency towards the changed
    # no-traffic value, so absolute frequency cannot be compared across cases.
    changed_no = scenarios["changed_stiffness"]["no_traffic"].model.natural_frequencies_hz[0]
    assert f_heavy < changed_no + 0.5


def test_stiffness_sweep_is_monotonic(fast_config: SimulationConfig) -> None:
    rows = run_sweep(fast_config, reductions=(0.0, 0.2, 0.4), mass_scales=(1.0,))
    frequencies = [row.first_natural_hz for row in rows]
    assert frequencies[0] > frequencies[1] > frequencies[2]
    assert all(row.frequency_shift_pct < 0 for row in rows[1:])


def test_explicit_damage_types_are_distinguishable(fast_config: SimulationConfig) -> None:
    """crack, loose_bolt and hole each shift frequency vs healthy and vs each other."""

    data = fast_config.to_dict()
    data["acquisition"]["duration_s"] = 10.0
    data["dataset"]["trials"] = 5
    config = SimulationConfig.from_dict(data)
    axis = config.acquisition.primary_axis
    fs = config.acquisition.sampling_rate_hz

    scenarios = {}
    for damage_type in ("crack", "loose_bolt", "hole"):
        scenarios[damage_type] = generate_dataset(config, damage_type=damage_type)

    healthy_trials = scenarios["crack"]["healthy"]["normal_traffic"].trials
    healthy_features = [
        extract_features(trial.axes[axis], fs) for trial in healthy_trials
    ]
    healthy_dominant = np.mean([r["dominant_frequency_hz"] for r in healthy_features])

    shifts = {}
    for damage_type in ("crack", "loose_bolt", "hole"):
        changed_trials = scenarios[damage_type]["changed_stiffness"]["normal_traffic"].trials
        changed_features = [
            extract_features(trial.axes[axis], fs) for trial in changed_trials
        ]
        shifts[damage_type] = float(
            np.mean([r["dominant_frequency_hz"] for r in changed_features])
        )
        assert shifts[damage_type] < healthy_dominant, damage_type

    # All three explicit proxies shift below healthy and differ from each other.
    assert len({round(value, 6) for value in shifts.values()}) == 3
    assert all(value < healthy_dominant for value in shifts.values())
