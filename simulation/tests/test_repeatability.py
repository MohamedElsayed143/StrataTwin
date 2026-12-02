from __future__ import annotations

import numpy as np

from stratatwin_sim.config import SimulationConfig
from stratatwin_sim.response import simulate_trial
from stratatwin_sim.scenarios import build_scenario_model


def test_same_seed_produces_identical_signals(fast_config: SimulationConfig) -> None:
    model = build_scenario_model(fast_config, "healthy")
    first = simulate_trial(model, fast_config, "healthy", 1)
    second = simulate_trial(model, fast_config, "healthy", 1)
    for axis in ("x", "y", "z"):
        assert np.array_equal(first.axes[axis], second.axes[axis])
    assert np.array_equal(first.time_s, second.time_s)


def test_different_trials_differ(fast_config: SimulationConfig) -> None:
    model = build_scenario_model(fast_config, "healthy")
    first = simulate_trial(model, fast_config, "healthy", 1)
    second = simulate_trial(model, fast_config, "healthy", 2)
    assert not np.array_equal(first.axes["x"], second.axes["x"])


def test_time_grid_is_uniform(fast_config: SimulationConfig) -> None:
    model = build_scenario_model(fast_config, "healthy")
    trial = simulate_trial(model, fast_config, "healthy", 1)
    dt = np.diff(trial.time_s)
    expected = 1.0 / fast_config.acquisition.sampling_rate_hz
    assert np.allclose(dt, expected, rtol=1e-9, atol=1e-12)
    assert trial.time_s[0] == 0.0
