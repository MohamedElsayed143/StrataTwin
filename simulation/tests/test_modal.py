from __future__ import annotations

import numpy as np
import pytest

from stratatwin_sim.bridge_model import build_bridge_model, resolve_global_node
from stratatwin_sim.config import SimulationConfig


def test_healthy_first_frequency_matches_target() -> None:
    config = SimulationConfig.from_dict(
        {"model": {"target_first_frequency_hz": 12.0, "n_modes": 3}}
    )
    model = build_bridge_model(config)
    assert model.natural_frequencies_hz[0] == pytest.approx(12.0, rel=1e-9)


def test_frequencies_are_sorted_and_positive() -> None:
    model = build_bridge_model(SimulationConfig.from_dict({"model": {"n_modes": 4}}))
    assert np.all(np.diff(model.natural_frequencies_hz) > 0)
    assert np.all(model.natural_frequencies_hz > 0)


def test_damage_lowers_first_frequency() -> None:
    config = SimulationConfig.from_dict(
        {
            "model": {"n_modes": 3},
            "damage": {"damaged_bays": [3, 4], "stiffness_reduction": 0.35},
        }
    )
    healthy = build_bridge_model(config, apply_damage=False)
    changed = build_bridge_model(config, apply_damage=True)
    assert changed.natural_frequencies_hz[0] < healthy.natural_frequencies_hz[0]


def test_mass_scaling_follows_inverse_sqrt_law() -> None:
    config = SimulationConfig.from_dict({"model": {"n_modes": 3}})
    base = build_bridge_model(config, mass_scale=1.0)
    heavy = build_bridge_model(config, mass_scale=4.0)
    assert heavy.natural_frequencies_hz[0] == pytest.approx(
        base.natural_frequencies_hz[0] / 2.0, rel=1e-9
    )


def test_explicit_damage_types_lower_first_frequency() -> None:
    """Each explicit damage proxy lowers the first frequency vs healthy."""

    config = SimulationConfig.from_dict({"model": {"n_modes": 3}})
    healthy = build_bridge_model(config, apply_damage=False)
    f_healthy = healthy.natural_frequencies_hz[0]

    for damage_type in ("crack", "loose_bolt", "hole"):
        damaged = build_bridge_model(
            config, apply_damage=True, damage_type=damage_type
        )
        assert damaged.natural_frequencies_hz[0] < f_healthy, damage_type


def test_damage_types_produce_distinct_frequency_shifts() -> None:
    """crack, loose_bolt and hole give different first-frequency shifts."""

    config = SimulationConfig.from_dict({"model": {"n_modes": 3}})
    healthy = build_bridge_model(config, apply_damage=False)
    f_healthy = healthy.natural_frequencies_hz[0]

    shifts = {}
    for damage_type in ("crack", "loose_bolt", "hole"):
        damaged = build_bridge_model(
            config, apply_damage=True, damage_type=damage_type
        )
        shifts[damage_type] = damaged.natural_frequencies_hz[0] / f_healthy - 1.0

    # hole removes the most stiffness, so it gives the largest drop.
    assert shifts["hole"] < shifts["crack"] < 0.0
    # loose_bolt is between crack and hole (two bays at 15% vs one at 20%).
    assert shifts["loose_bolt"] < shifts["crack"]


def test_changed_stiffness_uses_generic_profile() -> None:
    config = SimulationConfig.from_dict(
        {"damage": {"damaged_bays": [3, 4], "stiffness_reduction": 0.35}}
    )
    changed = build_bridge_model(config, apply_damage=True, damage_type="changed_stiffness")
    expected = build_bridge_model(config, apply_damage=True)
    assert changed.natural_frequencies_hz == pytest.approx(expected.natural_frequencies_hz)


def test_mode_shapes_are_mass_normalised() -> None:
    model = build_bridge_model(SimulationConfig.from_dict({"model": {"n_modes": 3}}))
    for mode in range(model.n_modes):
        phi = model.mode_shapes[:, mode]
        assert float(phi @ model.M @ phi) == pytest.approx(1.0, rel=1e-9)


def test_node_resolution() -> None:
    model = build_bridge_model(SimulationConfig.from_dict({"model": {"n_modes": 3}}))
    assert model.vertical_dof("midspan") >= 0
    assert model.vertical_dof(4) >= 0
    with pytest.raises(Exception):
        model.vertical_dof(0)
    assert resolve_global_node("midspan", 8) == 4
