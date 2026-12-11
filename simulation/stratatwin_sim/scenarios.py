"""Scenario orchestration for the Phase 1A virtual bridge simulation.

Two structural conditions are crossed with the three traffic load cases:

* ``healthy`` — the undamaged reduced-order truss.
* ``changed_stiffness`` — the same model with a controlled reduction in the
  stiffness of selected bays.  The reduction is either the generic
  ``changed_stiffness`` damage profile or one of the explicit proxies
  (``crack``, ``loose_bolt``, ``hole``); the condition label stays binary so the
  downstream contracts are unchanged.

* ``no_traffic`` / ``normal_traffic`` / ``heavy_traffic`` — how the bridge is
  excited and how much moving traffic mass it carries.

The structural condition changes stiffness.  The load case changes added mass,
excitation band and target amplitude.  Keeping them as separate dimensions is
what makes a per-load-case healthy baseline necessary: heavy traffic lowers the
measured frequency even when the bridge is healthy.
"""

from __future__ import annotations

from dataclasses import dataclass

from .bridge_model import BridgeModel, build_bridge_model
from .config import DEFAULT_LOAD_CASE, LoadCaseConfig, SimulationConfig
from .response import CONDITIONS, SignalTrial, simulate_trial


@dataclass
class Scenario:
    condition: str
    load_case: str
    model: BridgeModel
    trials: list[SignalTrial]
    damage_type: str | None = None


def build_scenario_model(
    config: SimulationConfig,
    condition: str,
    load_case: str | LoadCaseConfig = DEFAULT_LOAD_CASE,
    damage_type: str | None = None,
) -> BridgeModel:
    """Build the structural model for one condition and load case.

    Traffic is represented as an added mass ratio on the deck, so the model is
    solved with ``mass_scale = 1 + added_mass_ratio``.  ``damage_type`` selects
    which stiffness profile is applied to the damaged condition; leaving it
    ``None`` uses ``config.damage.type``.
    """

    if condition not in CONDITIONS:
        raise ValueError(f"condition must be one of {CONDITIONS}, got {condition!r}")
    case = config.load_case(load_case) if isinstance(load_case, str) else load_case
    return build_bridge_model(
        config,
        apply_damage=(condition == "changed_stiffness"),
        mass_scale=1.0 + float(case.added_mass_ratio),
        damage_type=damage_type,
    )


def generate_scenario(
    config: SimulationConfig,
    condition: str,
    load_case: str | LoadCaseConfig = DEFAULT_LOAD_CASE,
    damage_type: str | None = None,
) -> Scenario:
    case = config.load_case(load_case) if isinstance(load_case, str) else load_case
    model = build_scenario_model(config, condition, case, damage_type)
    trials = [
        simulate_trial(model, config, condition, trial, case, damage_type=damage_type)
        for trial in range(1, config.dataset.trials + 1)
    ]
    return Scenario(
        condition=condition,
        load_case=case.name,
        model=model,
        trials=trials,
        damage_type=trials[0].damage_type if trials else None,
    )


def _selected_load_cases(
    config: SimulationConfig,
    load_cases: list[str] | tuple[str, ...] | None,
) -> list[str]:
    if load_cases:
        for name in load_cases:
            config.load_case(name)  # validate early
        return list(load_cases)
    return [case.name for case in config.load_cases]


def generate_condition(
    config: SimulationConfig,
    condition: str,
    load_cases: list[str] | tuple[str, ...] | None = None,
    damage_type: str | None = None,
) -> dict[str, Scenario]:
    """Generate one structural condition for every selected load case."""

    return {
        name: generate_scenario(config, condition, name, damage_type)
        for name in _selected_load_cases(config, load_cases)
    }


def generate_dataset(
    config: SimulationConfig,
    load_cases: list[str] | tuple[str, ...] | None = None,
    damage_type: str | None = None,
) -> dict[str, dict[str, Scenario]]:
    """Generate the full condition × load-case grid for one damage type.

    The result is keyed ``scenarios[condition][load_case]``.  The damaged
    condition is always keyed ``changed_stiffness``; the selected explicit
    damage type (if any) is carried on each :class:`Scenario` and on the trial
    metadata.  Generate one dataset per damage type and write it to its own
    output directory when several types are needed.
    """

    if damage_type is not None:
        # Validate early so a typo fails before any model is solved.
        config.damage.profile_for(damage_type)
    names = _selected_load_cases(config, load_cases)
    return {
        condition: generate_condition(config, condition, names, damage_type)
        for condition in CONDITIONS
    }
