from __future__ import annotations

import pytest

from stratatwin_sim.config import ConfigError, SimulationConfig, load_config


def test_builtin_defaults_validate() -> None:
    config = SimulationConfig()
    config.validate()
    assert config.model.n_bays == 8
    assert config.model.n_modes == 5
    assert config.acquisition.sampling_rate_hz == 500.0
    assert [case.name for case in config.load_cases] == [
        "no_traffic",
        "normal_traffic",
        "heavy_traffic",
    ]
    assert config.load_case("normal_traffic").added_mass_ratio == 0.05


def test_partial_load_case_override_merges_by_name() -> None:
    config = SimulationConfig.from_dict(
        {"load_cases": [{"name": "heavy_traffic", "target_rms_acceleration": 2.0}]}
    )
    assert config.load_case("heavy_traffic").target_rms_acceleration == 2.0
    assert config.load_case("heavy_traffic").added_mass_ratio == 0.15
    assert config.load_case("normal_traffic").target_rms_acceleration == 0.5


def test_load_case_band_is_normalised_to_tuple() -> None:
    config = SimulationConfig.from_dict(
        {"load_cases": [{"name": "no_traffic", "band_hz": [1.0, 18.0]}]}
    )
    assert config.load_case("no_traffic").band_hz == (1.0, 18.0)


def test_partial_override_keeps_other_defaults() -> None:
    config = SimulationConfig.from_dict({"damage": {"stiffness_reduction": 0.5}})
    assert config.damage.stiffness_reduction == 0.5
    assert config.model.n_bays == 8
    assert config.acquisition.duration_s == 10.0


def test_band_list_is_normalised_to_tuple() -> None:
    config = SimulationConfig.from_dict({"excitation": {"band_hz": [1.0, 25.0]}})
    assert config.excitation.band_hz == (1.0, 25.0)


@pytest.mark.parametrize(
    "override",
    [
        {"model": {"n_bays": 2, "n_modes": 5}},
        {"model": {"damping_ratio": 1.0}},
        {"damage": {"stiffness_reduction": 1.0}},
        {"damage": {"damaged_bays": [99]}},
        {"acquisition": {"sampling_rate_hz": 10.0}},
        {"dataset": {"trials": 1}},
        {"dataset": {"batch_samples": 5000}},
        {"excitation": {"kind": "unknown"}},
        {"noise": {"rms": -0.1}},
        {"load_cases": [{"name": "rush_hour"}]},
        {"load_cases": [{"name": "no_traffic", "added_mass_ratio": -0.1}]},
        {"load_cases": [{"name": "normal_traffic", "target_rms_acceleration": 0.0}]},
        {"load_cases": [{"name": "heavy_traffic", "band_hz": [20.0, 10.0]}]},
        {"load_cases": [{"name": "no_traffic", "band_hz": [1.0, 300.0]}]},
    ],
)
def test_invalid_configs_raise(override: dict) -> None:
    with pytest.raises(ConfigError):
        SimulationConfig.from_dict(override)


def test_load_preset_merges_builtin_defaults() -> None:
    config = load_config("configs/changed_stiffness.json")
    assert config.damage.stiffness_reduction == 0.5
    assert config.model.target_first_frequency_hz == 10.0


def test_damage_type_defaults_to_changed_stiffness() -> None:
    config = SimulationConfig()
    assert config.damage.type == "changed_stiffness"
    assert config.damage.profile_for("changed_stiffness").damaged_bays == [3, 4]
    assert config.damage.profile_for("changed_stiffness").stiffness_reduction == 0.35


def test_explicit_damage_profiles_have_expected_values() -> None:
    config = SimulationConfig()
    profiles = config.damage.profiles
    assert profiles["crack"].damaged_bays == [4]
    assert profiles["crack"].stiffness_reduction == 0.20
    assert profiles["loose_bolt"].damaged_bays == [3, 4]
    assert profiles["loose_bolt"].stiffness_reduction == 0.15
    assert profiles["hole"].damaged_bays == [4]
    assert profiles["hole"].stiffness_reduction == 0.50


def test_damage_profile_for_unknown_type_raises() -> None:
    config = SimulationConfig()
    with pytest.raises(ConfigError):
        config.damage.profile_for("spall")


def test_invalid_damage_type_raises() -> None:
    with pytest.raises(ConfigError):
        SimulationConfig.from_dict({"damage": {"type": "spall"}})


def test_invalid_damage_profile_raises() -> None:
    with pytest.raises(ConfigError):
        SimulationConfig.from_dict(
            {"damage": {"profiles": {"crack": {"damaged_bays": [99]}}}}
        )


def test_damage_type_preset_loads() -> None:
    config = load_config("configs/crack.json")
    assert config.damage.type == "crack"
    assert config.damage.profile_for("crack").damaged_bays == [4]
    assert config.damage.profile_for("crack").stiffness_reduction == 0.20

    config = load_config("configs/loose_bolt.json")
    assert config.damage.type == "loose_bolt"
    assert config.damage.profile_for("loose_bolt").damaged_bays == [3, 4]
    assert config.damage.profile_for("loose_bolt").stiffness_reduction == 0.15

    config = load_config("configs/hole.json")
    assert config.damage.type == "hole"
    assert config.damage.profile_for("hole").damaged_bays == [4]
    assert config.damage.profile_for("hole").stiffness_reduction == 0.50
