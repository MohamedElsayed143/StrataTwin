"""Time-domain vibration response of the reduced-order bridge model.

The response is obtained by modal superposition: each mode is integrated as an
independent damped oscillator driven by the modal projection of the excitation.
The accelerometer output is the modal sum of modal accelerations at the sensor
node.  Optional band-limited measurement noise and cross-axis leakage are added
to produce a realistic three-axis record.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy import signal

from .bridge_model import BridgeModel, resolve_global_node
from .config import (
    DAMAGE_TYPE_NAMES,
    DEFAULT_DAMAGE_TYPE,
    DEFAULT_LOAD_CASE,
    LOAD_CASE_NAMES,
    NO_DAMAGE,
    LoadCaseConfig,
    SimulationConfig,
)


# CSV condition labels stay binary for Pair 2. The explicit damage type is an
# additional, traceable dimension in the signal metadata and the CSV column.
CONDITIONS = ("healthy", "changed_stiffness")


@dataclass
class SignalTrial:
    """One simulated three-axis acquisition trial."""

    condition: str
    trial: int
    time_s: np.ndarray
    axes: dict[str, np.ndarray]
    load_case: str = DEFAULT_LOAD_CASE
    damage_type: str = NO_DAMAGE
    metadata: dict[str, Any] = field(default_factory=dict)


def trial_seed(
    config: SimulationConfig,
    condition: str,
    trial: int,
    load_case: str = DEFAULT_LOAD_CASE,
    damage_type: str = DEFAULT_DAMAGE_TYPE,
) -> int:
    """Deterministic, condition-/load-/damage-aware seed for one trial.

    ``changed_stiffness`` keeps its original seed so existing datasets remain
    reproducible. Explicit damage types get additional, distinct offsets.
    """

    if load_case not in LOAD_CASE_NAMES:
        raise ValueError(
            f"load_case must be one of {LOAD_CASE_NAMES}, got {load_case!r}"
        )
    if condition not in CONDITIONS:
        raise ValueError(f"condition must be one of {CONDITIONS}, got {condition!r}")

    condition_offset = 0 if condition == "healthy" else 1
    load_index = LOAD_CASE_NAMES.index(load_case)
    damage_offset = 0
    if condition != "healthy":
        if damage_type not in DAMAGE_TYPE_NAMES:
            raise ValueError(
                f"damage_type must be one of {DAMAGE_TYPE_NAMES}, got {damage_type!r}"
            )
        damage_offset = DAMAGE_TYPE_NAMES.index(damage_type) * 10_000
    return int(
        config.dataset.seed
        + trial * 1000
        + condition_offset * 500_000
        + load_index * 50_000
        + damage_offset
    )


def bridge_state_for(condition: str, load_case: str) -> str:
    """Illustrative backend state label for a condition/load-case pair.

    The label is a presentation mapping, not a validated decision rule.  The
    backend accepts all four values, so using them exercises every branch of the
    downstream consumer.
    """

    if condition == "healthy":
        return "HEALTHY" if load_case == "no_traffic" else "NORMAL_LOAD"
    return "CRITICAL_ANOMALY" if load_case == "heavy_traffic" else "WARNING_STRESS"


def _resolve_load_case(
    config: SimulationConfig,
    load_case: str | LoadCaseConfig | None,
) -> LoadCaseConfig:
    if load_case is None:
        return config.load_case(DEFAULT_LOAD_CASE)
    if isinstance(load_case, LoadCaseConfig):
        return load_case
    return config.load_case(load_case)



def _band_limited_noise(
    rng: np.random.Generator,
    n: int,
    fs: float,
    band: tuple[float, float],
    rms: float,
) -> np.ndarray:
    white = rng.standard_normal(n)
    low, high = band
    sos = signal.butter(4, [low, high], btype="bandpass", fs=fs, output="sos")
    filtered = signal.sosfiltfilt(sos, white)
    filtered -= filtered.mean()
    std = float(filtered.std())
    if std < 1e-12:
        return np.zeros(n)
    return filtered / std * rms


def _build_force(
    config: SimulationConfig,
    rng: np.random.Generator,
    time_s: np.ndarray,
    load_case: LoadCaseConfig,
) -> np.ndarray:
    e = config.excitation
    fs = config.acquisition.sampling_rate_hz
    n = len(time_s)
    band = load_case.band_hz if load_case.band_hz is not None else e.band_hz

    if e.kind == "band_limited_random":
        return _band_limited_noise(rng, n, fs, band, e.amplitude)

    if e.kind == "impulse":
        centre = 0.05
        width = max(e.impulse_width_s, 1.0 / fs)
        return e.amplitude * np.exp(-(((time_s - centre) / width) ** 2))

    if e.kind == "harmonic":
        return e.amplitude * np.sin(2.0 * math.pi * e.harmonic_frequency_hz * time_s)

    raise ValueError(f"unsupported excitation kind: {e.kind!r}")


def _modal_acceleration(
    model: BridgeModel,
    config: SimulationConfig,
    force_at_dofs: np.ndarray,
    time_s: np.ndarray,
    sensor_dof: int,
) -> np.ndarray:
    """Return the modal-superposition acceleration at the sensor node.

    The reduced-order model neglects the static feedthrough term (``D = 0``) and
    reports the resonant modal contribution only.  This is an idealisation: it
    keeps the low modes dominant, which is how an ambient-vibration measurement
    of a bridge behaves, instead of adding a broadband term that would be an
    artefact of modelling the excitation as a point force.
    """

    zeta = config.model.damping_ratio
    acceleration = np.zeros(len(time_s), dtype=float)

    for mode in range(model.n_modes):
        omega = 2.0 * math.pi * float(model.natural_frequencies_hz[mode])
        phi = model.mode_shapes[:, mode]
        modal_force = force_at_dofs @ phi

        # State-space form of q'' + 2*zeta*omega*q' + omega^2*q = p(t).
        # With D = 0 the output is the resonant part -2*zeta*omega*q' - omega^2*q.
        A = np.array([[0.0, 1.0], [-(omega ** 2), -2.0 * zeta * omega]])
        B = np.array([[0.0], [1.0]])
        C = np.array([[-(omega ** 2), -2.0 * zeta * omega]])
        D = np.array([[0.0]])

        system = signal.StateSpace(A, B, C, D)
        _, modal_accel, _ = signal.lsim(system, U=modal_force, T=time_s)
        acceleration += float(phi[sensor_dof]) * modal_accel.ravel()

    return acceleration


def simulate_trial(
    model: BridgeModel,
    config: SimulationConfig,
    condition: str,
    trial: int,
    load_case: str | LoadCaseConfig | None = None,
    *,
    damage_type: str | None = None,
) -> SignalTrial:
    """Simulate one trial for ``condition`` using an already-solved model.

    ``model`` must already include the added traffic mass of ``load_case`` (use
    :func:`stratatwin_sim.scenarios.build_scenario_model`).  This function only
    applies the load case's excitation band, target amplitude, seed and metadata;
    it does not change the modal properties.
    """

    if condition not in CONDITIONS:
        raise ValueError(f"condition must be one of {CONDITIONS}, got {condition!r}")

    if condition == "healthy":
        trial_damage_type = NO_DAMAGE
    else:
        trial_damage_type = damage_type or config.damage.type
        if trial_damage_type not in DAMAGE_TYPE_NAMES:
            raise ValueError(
                f"damage_type must be one of {DAMAGE_TYPE_NAMES}, "
                f"got {trial_damage_type!r}"
            )

    case = _resolve_load_case(config, load_case)
    target_rms = (
        case.target_rms_acceleration
        if case.target_rms_acceleration is not None
        else config.acquisition.target_rms_acceleration
    )
    band = case.band_hz if case.band_hz is not None else config.excitation.band_hz

    fs = float(config.acquisition.sampling_rate_hz)
    duration = float(config.acquisition.duration_s)
    n_samples = int(round(fs * duration))

    warmup = 0.0 if config.excitation.kind == "impulse" else float(config.excitation.warmup_s)
    n_warmup = int(round(warmup * fs))
    n_total = n_warmup + n_samples

    time_total = np.arange(n_total, dtype=float) / fs
    seed = trial_seed(
        config,
        condition,
        trial,
        case.name,
        DEFAULT_DAMAGE_TYPE if condition == "healthy" else trial_damage_type,
    )
    rng = np.random.default_rng(seed)

    force = _build_force(config, rng, time_total, case)
    force_at_dofs = np.zeros((n_total, model.n_dofs), dtype=float)
    excitation_dof = model.vertical_dof(config.excitation.node)
    force_at_dofs[:, excitation_dof] = force

    sensor_dof = model.vertical_dof(config.acquisition.sensor_node)
    acceleration = _modal_acceleration(model, config, force_at_dofs, time_total, sensor_dof)
    acceleration = acceleration[n_warmup:]

    # Normalise each load case to its own target RMS.  This preserves the
    # physically expected amplitude ordering (no traffic < normal < heavy) while
    # removing the arbitrary trial-to-trial excitation energy.
    rms = float(np.sqrt(np.mean(acceleration ** 2)))
    if rms < 1e-15:
        raise ValueError(
            "simulated response has zero energy; check the sensor/excitation node "
            "and the excitation configuration"
        )
    main = acceleration * (target_rms / rms)

    noise_rms = float(config.noise.rms)
    axes: dict[str, np.ndarray] = {}
    primary = config.acquisition.primary_axis
    if primary == "x":
        ratios = {
            "x": 1.0,
            "y": config.acquisition.cross_axis_ratio_y,
            "z": config.acquisition.cross_axis_ratio_z,
        }
    else:
        # Non-default primary axes keep the two remaining axes at a small,
        # fixed leakage ratio.  This is a modelling assumption, not a claim
        # about the real sensor orientation.
        ratios = {axis: (1.0 if axis == primary else 0.15) for axis in ("x", "y", "z")}

    for axis in ("x", "y", "z"):
        component = main * ratios[axis]
        if noise_rms > 0:
            component = component + rng.normal(0.0, noise_rms, size=n_samples)
        axes[axis] = component

    if condition == "healthy":
        damage_profile = {
            "description": "No damage",
            "damaged_bays": [],
            "stiffness_reduction": 0.0,
        }
    else:
        profile = config.damage.profile_for(trial_damage_type)
        damage_profile = {
            "description": profile.description,
            "damaged_bays": list(profile.damaged_bays),
            "stiffness_reduction": float(profile.stiffness_reduction),
        }

    metadata = {
        "condition": condition,
        "trial": trial,
        "load_case": case.name,
        "load_case_description": case.description,
        "seed": seed,
        "sampling_rate_hz": fs,
        "duration_s": duration,
        "sample_count": n_samples,
        "unit": config.acquisition.unit,
        "primary_axis": primary,
        "sensor_global_node": resolve_global_node(config.acquisition.sensor_node, model.n_bays),
        "excitation_kind": config.excitation.kind,
        "excitation_band_hz": [float(band[0]), float(band[1])],
        "target_rms_acceleration": float(target_rms),
        "added_mass_ratio": float(case.added_mass_ratio),
        "natural_frequencies_hz": [round(float(f), 6) for f in model.natural_frequencies_hz],
        "damping_ratio": config.model.damping_ratio,
        "damage_type": trial_damage_type,
        "damage_profile": damage_profile,
        "stiffness_reduction": float(damage_profile["stiffness_reduction"]),
        "damaged_bays": list(damage_profile["damaged_bays"]),
        "bridge_state": bridge_state_for(condition, case.name),
    }

    time_s = np.arange(n_samples, dtype=float) / fs
    return SignalTrial(
        condition=condition,
        trial=trial,
        load_case=case.name,
        damage_type=trial_damage_type,
        time_s=time_s,
        axes=axes,
        metadata=metadata,
    )
