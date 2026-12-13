"""Configuration model for the StrataTwin Phase 1A virtual bridge simulation.

All parameters are explicit and validated so that a generated dataset can always
be traced back to the exact model and acquisition settings that produced it.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when a simulation configuration is invalid."""


@dataclass
class ModelConfig:
    """Reduced-order structural model of the truss bridge."""

    span_m: float = 1.0
    n_bays: int = 8
    deck_mass_kg: float = 2.0
    target_first_frequency_hz: float = 10.0
    damping_ratio: float = 0.02
    n_modes: int = 5
    support_condition: str = "simply-supported"


DAMAGE_TYPE_NAMES: tuple[str, str, str, str] = (
    "changed_stiffness",
    "crack",
    "loose_bolt",
    "hole",
)
DEFAULT_DAMAGE_TYPE = "changed_stiffness"
NO_DAMAGE = "none"


@dataclass
class DamageProfileConfig:
    """A named structural-damage proxy applied to selected bays.

    Phase 1A is a 1D beam idealisation, so each damage type is represented by a
    local bending-stiffness reduction. The type changes *where* and *how much*
    stiffness is removed; it is not a physical crack, bolt or cut-out model.
    """

    description: str = ""
    damaged_bays: list[int] = field(default_factory=list)
    stiffness_reduction: float = 0.0


def default_damage_profiles() -> dict[str, DamageProfileConfig]:
    """Illustrative local stiffness proxies for the explicit damage types."""

    return {
        "crack": DamageProfileConfig(
            description=(
                "Local crack proxy: a single mid-span bay loses part of its "
                "bending stiffness."
            ),
            damaged_bays=[4],
            stiffness_reduction=0.20,
        ),
        "loose_bolt": DamageProfileConfig(
            description=(
                "Loose-joint proxy: two bays adjacent to the mid-span node lose "
                "part of their bending stiffness."
            ),
            damaged_bays=[3, 4],
            stiffness_reduction=0.15,
        ),
        "hole": DamageProfileConfig(
            description=(
                "Hole / section-loss proxy: one mid-span bay loses a larger "
                "fraction of its bending stiffness."
            ),
            damaged_bays=[4],
            stiffness_reduction=0.50,
        ),
    }


@dataclass
class DamageConfig:
    """Controlled stiffness changes used by the damaged scenarios.

    ``damaged_bays`` / ``stiffness_reduction`` remain the generic
    ``changed_stiffness`` scenario and keep existing datasets and figures stable.
    ``type`` selects which profile is applied, and ``profiles`` holds the
    explicit crack / loose-bolt / hole proxies.
    """

    type: str = DEFAULT_DAMAGE_TYPE
    damaged_bays: list[int] = field(default_factory=lambda: [3, 4])
    stiffness_reduction: float = 0.35
    profiles: dict[str, DamageProfileConfig] = field(
        default_factory=default_damage_profiles
    )

    def profile_for(self, damage_type: str | None = None) -> DamageProfileConfig:
        """Return the stiffness profile for a damage type."""

        name = self.type if damage_type is None else damage_type
        if name not in DAMAGE_TYPE_NAMES:
            raise ConfigError(
                f"unknown damage type {name!r}; expected one of {DAMAGE_TYPE_NAMES}"
            )
        if name == DEFAULT_DAMAGE_TYPE:
            return DamageProfileConfig(
                description="Generic controlled stiffness reduction",
                damaged_bays=list(self.damaged_bays),
                stiffness_reduction=self.stiffness_reduction,
            )
        try:
            return self.profiles[name]
        except KeyError as exc:
            raise ConfigError(f"missing damage profile for {name!r}") from exc


@dataclass
class ExcitationConfig:
    """Excitation applied to the bridge model."""

    kind: str = "band_limited_random"  # band_limited_random | impulse | harmonic
    node: str | int = "midspan"
    band_hz: tuple[float, float] = (0.5, 30.0)
    amplitude: float = 1.0
    harmonic_frequency_hz: float = 10.0
    impulse_width_s: float = 0.005
    warmup_s: float = 1.0


@dataclass
class AcquisitionConfig:
    """Simulated sensor acquisition settings."""

    sampling_rate_hz: float = 500.0
    duration_s: float = 10.0
    unit: str = "m/s^2"
    primary_axis: str = "x"
    cross_axis_ratio_y: float = 0.15
    cross_axis_ratio_z: float = 0.10
    sensor_node: str | int = "midspan"
    target_rms_acceleration: float = 0.5


@dataclass
class NoiseConfig:
    """Measurement noise added to each axis."""

    rms: float = 0.01


@dataclass
class DatasetConfig:
    """Dataset generation settings."""

    trials: int = 5
    seed: int = 100
    batch_samples: int = 500
    device_id: str = "SIM_PY_01"
    sensor_id: str = "ADXL345_Sim"
    session_prefix: str = "SIM"


LOAD_CASE_NAMES: tuple[str, str, str] = (
    "no_traffic",
    "normal_traffic",
    "heavy_traffic",
)
DEFAULT_LOAD_CASE = "normal_traffic"


@dataclass
class LoadCaseConfig:
    """One traffic load case applied to the same structural model.

    A load case does not change the bridge's stiffness.  It changes how the
    bridge is excited and how much moving traffic mass it carries.  That matters
    because traffic changes the measured frequency too: a heavy traffic case
    shifts the spectrum down even when the structure is healthy.  A detector
    therefore needs a healthy baseline for each load case, not one global
    baseline.
    """

    name: str
    description: str = ""
    added_mass_ratio: float = 0.0
    target_rms_acceleration: float | None = None
    band_hz: tuple[float, float] | None = None


def default_load_cases() -> list[LoadCaseConfig]:
    """The three traffic load cases defined by the project brief."""

    return [
        LoadCaseConfig(
            name="no_traffic",
            description=(
                "Ambient excitation only (wind and micro-tremor). Low amplitude, "
                "no added traffic mass."
            ),
            added_mass_ratio=0.0,
            target_rms_acceleration=0.05,
            band_hz=(0.5, 20.0),
        ),
        LoadCaseConfig(
            name="normal_traffic",
            description=(
                "Light, intermittent vehicle traffic: moderate excitation and a "
                "small moving mass."
            ),
            added_mass_ratio=0.05,
            target_rms_acceleration=0.5,
            band_hz=(0.5, 30.0),
        ),
        LoadCaseConfig(
            name="heavy_traffic",
            description=(
                "Dense or heavy vehicle traffic: larger excitation and a larger "
                "added mass."
            ),
            added_mass_ratio=0.15,
            target_rms_acceleration=1.5,
            band_hz=(0.5, 30.0),
        ),
    ]


def _load_cases_from_dict(raw: Any, defaults: list[dict[str, Any]]) -> list[LoadCaseConfig]:
    """Merge a partial ``load_cases`` override over the built-in defaults.

    A preset only has to name the case it changes, for example::

        {"load_cases": [{"name": "heavy_traffic", "target_rms_acceleration": 2.0}]}

    Unknown or duplicate names are rejected so a typo cannot silently create a
    fourth, unused load case.
    """

    if raw is None:
        raw = []
    if not isinstance(raw, list):
        raise ConfigError("load_cases must be a list of objects")

    by_name = {entry["name"]: dict(entry) for entry in defaults}
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise ConfigError("each load_cases entry must be an object")
        name = item.get("name")
        if not isinstance(name, str) or not name:
            raise ConfigError("each load_cases entry needs a non-empty 'name'")
        if name not in by_name:
            raise ConfigError(
                f"unknown load case {name!r}; expected one of {LOAD_CASE_NAMES}"
            )
        if name in seen:
            raise ConfigError(f"load case {name!r} is specified more than once")
        seen.add(name)
        by_name[name].update(item)

    cases: list[LoadCaseConfig] = []
    for name in LOAD_CASE_NAMES:
        entry = dict(by_name[name])
        band = entry.get("band_hz")
        if band is not None:
            entry["band_hz"] = tuple(band)
        cases.append(LoadCaseConfig(**entry))
    return cases


def _damage_from_dict(raw: dict[str, Any]) -> DamageConfig:
    """Build a DamageConfig, converting nested profile dictionaries to dataclasses."""

    profiles_raw = raw.get("profiles", {})
    if not isinstance(profiles_raw, dict):
        raise ConfigError("damage.profiles must be an object")
    profiles: dict[str, DamageProfileConfig] = {}
    for name, entry in profiles_raw.items():
        if not isinstance(entry, dict):
            raise ConfigError(f"damage.profiles[{name}] must be an object")
        profiles[name] = DamageProfileConfig(**entry)
    return DamageConfig(
        type=raw.get("type", DEFAULT_DAMAGE_TYPE),
        damaged_bays=raw.get("damaged_bays", [3, 4]),
        stiffness_reduction=raw.get("stiffness_reduction", 0.35),
        profiles=profiles,
    )


@dataclass
class SimulationConfig:
    """Top-level simulation configuration."""

    model: ModelConfig = field(default_factory=ModelConfig)
    damage: DamageConfig = field(default_factory=DamageConfig)
    excitation: ExcitationConfig = field(default_factory=ExcitationConfig)
    acquisition: AcquisitionConfig = field(default_factory=AcquisitionConfig)
    noise: NoiseConfig = field(default_factory=NoiseConfig)
    dataset: DatasetConfig = field(default_factory=DatasetConfig)
    load_cases: list[LoadCaseConfig] = field(default_factory=default_load_cases)

    def load_case(self, name: str) -> LoadCaseConfig:
        """Return a configured load case by name."""

        for case in self.load_cases:
            if case.name == name:
                return case
        raise ConfigError(
            f"unknown load case {name!r}; expected one of "
            f"{tuple(case.name for case in self.load_cases)}"
        )

    # -- validation ---------------------------------------------------------
    def validate(self) -> None:
        m = self.model
        if not math.isfinite(m.span_m) or m.span_m <= 0:
            raise ConfigError("model.span_m must be a positive finite number")
        if m.n_bays < 2:
            raise ConfigError("model.n_bays must be at least 2")
        if not math.isfinite(m.deck_mass_kg) or m.deck_mass_kg <= 0:
            raise ConfigError("model.deck_mass_kg must be positive")
        if not math.isfinite(m.target_first_frequency_hz) or m.target_first_frequency_hz <= 0:
            raise ConfigError("model.target_first_frequency_hz must be positive")
        if not (0.0 <= m.damping_ratio < 1.0):
            raise ConfigError("model.damping_ratio must be in [0, 1)")
        # Two vertical displacements are fixed at the supports, leaving two DOFs
        # (vertical displacement + rotation) per internal node.
        n_free = 2 * m.n_bays
        if not (1 <= m.n_modes <= n_free):
            raise ConfigError(
                f"model.n_modes must be between 1 and {n_free} for n_bays={m.n_bays}"
            )
        if m.support_condition != "simply-supported":
            raise ConfigError("only 'simply-supported' support_condition is supported")

        d = self.damage
        if d.type not in DAMAGE_TYPE_NAMES:
            raise ConfigError(
                f"damage.type must be one of {DAMAGE_TYPE_NAMES}, got {d.type!r}"
            )
        for bay in d.damaged_bays:
            if not isinstance(bay, int) or not (0 <= bay < m.n_bays):
                raise ConfigError(
                    f"damage.damaged_bays entries must be integers in [0, {m.n_bays - 1}]"
                )
        if not (0.0 <= d.stiffness_reduction < 1.0):
            raise ConfigError("damage.stiffness_reduction must be in [0, 1)")

        explicit_names = set(DAMAGE_TYPE_NAMES) - {DEFAULT_DAMAGE_TYPE}
        if set(d.profiles) != explicit_names:
            raise ConfigError(
                "damage.profiles must define exactly "
                f"{tuple(sorted(explicit_names))}; got {tuple(sorted(d.profiles))}"
            )
        for name, profile in d.profiles.items():
            for bay in profile.damaged_bays:
                if not isinstance(bay, int) or not (0 <= bay < m.n_bays):
                    raise ConfigError(
                        f"damage.profiles[{name}].damaged_bays entries must be "
                        f"integers in [0, {m.n_bays - 1}]"
                    )
            if not (0.0 <= profile.stiffness_reduction < 1.0):
                raise ConfigError(
                    f"damage.profiles[{name}].stiffness_reduction must be in [0, 1)"
                )

        e = self.excitation
        if e.kind not in {"band_limited_random", "impulse", "harmonic"}:
            raise ConfigError(
                "excitation.kind must be one of band_limited_random, impulse, harmonic"
            )
        low, high = e.band_hz
        if not (0 < low < high):
            raise ConfigError("excitation.band_hz must satisfy 0 < low < high")
        if not math.isfinite(e.amplitude) or e.amplitude <= 0:
            raise ConfigError("excitation.amplitude must be positive")
        if e.warmup_s < 0:
            raise ConfigError("excitation.warmup_s must be non-negative")

        a = self.acquisition
        if not math.isfinite(a.sampling_rate_hz) or a.sampling_rate_hz <= 0:
            raise ConfigError("acquisition.sampling_rate_hz must be positive")
        if a.sampling_rate_hz <= 2.0 * high:
            raise ConfigError(
                "acquisition.sampling_rate_hz must exceed twice the excitation band upper "
                f"limit ({2.0 * high} Hz) to respect Nyquist"
            )
        if a.duration_s <= 0:
            raise ConfigError("acquisition.duration_s must be positive")
        if a.primary_axis not in {"x", "y", "z"}:
            raise ConfigError("acquisition.primary_axis must be x, y, or z")
        if a.sampling_rate_hz * a.duration_s < 16:
            raise ConfigError(
                "a dataset trial must contain at least 16 samples for the signal pipeline"
            )
        if not math.isfinite(a.target_rms_acceleration) or a.target_rms_acceleration <= 0:
            raise ConfigError("acquisition.target_rms_acceleration must be positive")
        for ratio in (a.cross_axis_ratio_y, a.cross_axis_ratio_z):
            if ratio < 0:
                raise ConfigError("cross-axis ratios must be non-negative")

        if not math.isfinite(self.noise.rms) or self.noise.rms < 0:
            raise ConfigError("noise.rms must be non-negative")

        ds = self.dataset
        if ds.trials < 2:
            raise ConfigError(
                "dataset.trials must be at least 2 so a healthy baseline can be built"
            )
        if ds.seed < 0:
            raise ConfigError("dataset.seed must be non-negative")
        if not (1 <= ds.batch_samples <= 4096):
            raise ConfigError("dataset.batch_samples must be in [1, 4096]")

        cases = self.load_cases
        names = [case.name for case in cases]
        if len(names) != len(set(names)):
            raise ConfigError("load_cases names must be unique")
        missing = [name for name in LOAD_CASE_NAMES if name not in names]
        extra = [name for name in names if name not in LOAD_CASE_NAMES]
        if missing or extra:
            raise ConfigError(
                "load_cases must define exactly "
                f"{LOAD_CASE_NAMES}; missing={missing}, unexpected={extra}"
            )
        for case in cases:
            if not math.isfinite(case.added_mass_ratio) or case.added_mass_ratio < 0:
                raise ConfigError(
                    f"load_cases[{case.name}].added_mass_ratio must be non-negative"
                )
            if case.added_mass_ratio >= 5.0:
                raise ConfigError(
                    f"load_cases[{case.name}].added_mass_ratio must be below 5.0"
                )
            if case.target_rms_acceleration is not None:
                if (
                    not math.isfinite(case.target_rms_acceleration)
                    or case.target_rms_acceleration <= 0
                ):
                    raise ConfigError(
                        f"load_cases[{case.name}].target_rms_acceleration must be positive"
                    )
            if case.band_hz is not None:
                case_low, case_high = case.band_hz
                if not (0 < case_low < case_high):
                    raise ConfigError(
                        f"load_cases[{case.name}].band_hz must satisfy 0 < low < high"
                    )
                if case_high > a.sampling_rate_hz / 2.0:
                    raise ConfigError(
                        f"load_cases[{case.name}].band_hz upper limit must respect "
                        f"the {a.sampling_rate_hz / 2.0:g} Hz Nyquist limit"
                    )

    # -- serialisation ------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SimulationConfig":
        source = data or {}
        defaults = _defaults()
        merged = _deep_merge(_defaults(), source)
        config = cls(
            model=ModelConfig(**merged["model"]),
            damage=_damage_from_dict(merged["damage"]),
            excitation=ExcitationConfig(**merged["excitation"]),
            acquisition=AcquisitionConfig(**merged["acquisition"]),
            noise=NoiseConfig(**merged["noise"]),
            dataset=DatasetConfig(**merged["dataset"]),
            load_cases=_load_cases_from_dict(
                source.get("load_cases"), defaults["load_cases"]
            ),
        )
        # JSON has no tuples; normalise the bands to tuples.
        config.excitation.band_hz = tuple(config.excitation.band_hz)
        config.validate()
        return config


def _defaults() -> dict[str, Any]:
    return SimulationConfig().to_dict()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | Path) -> SimulationConfig:
    """Load and validate a JSON configuration file."""

    config_path = Path(path)
    if not config_path.is_file():
        raise ConfigError(f"configuration file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ConfigError("configuration root must be a JSON object")
    return SimulationConfig.from_dict(data)
