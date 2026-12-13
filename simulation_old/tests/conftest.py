from __future__ import annotations

import pytest

from stratatwin_sim.config import SimulationConfig


@pytest.fixture()
def fast_config_dict() -> dict:
    """A smaller configuration to keep the test suite quick."""

    return {
        "model": {
            "n_bays": 8,
            "deck_mass_kg": 2.0,
            "target_first_frequency_hz": 10.0,
            "damping_ratio": 0.02,
            "n_modes": 3,
        },
        "acquisition": {
            "sampling_rate_hz": 500.0,
            "duration_s": 5.0,
        },
        "excitation": {"warmup_s": 0.5},
        "dataset": {"trials": 3, "seed": 100},
    }


@pytest.fixture()
def fast_config(fast_config_dict: dict) -> SimulationConfig:
    return SimulationConfig.from_dict(fast_config_dict)
