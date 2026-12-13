"""StrataTwin Phase 1A — virtual bridge simulation package.

A reduced-order, configurable truss-bridge vibration simulator that produces
healthy and changed-stiffness datasets for the signal-processing and backend
workstreams.

This is a mathematical synthetic-signal generator, not a finite-element model
and not a physically validated structural simulation.
"""

from __future__ import annotations

__version__ = "1.0.0"

from .bridge_model import BridgeModel, build_bridge_model
from .config import (
    DAMAGE_TYPE_NAMES,
    DEFAULT_DAMAGE_TYPE,
    DEFAULT_LOAD_CASE,
    LOAD_CASE_NAMES,
    NO_DAMAGE,
    ConfigError,
    LoadCaseConfig,
    SimulationConfig,
    load_config,
)
from .export import validate_batch_payload, write_dataset
from .features import extract_features
from .response import CONDITIONS, SignalTrial, bridge_state_for, simulate_trial
from .scenarios import Scenario, generate_dataset, generate_scenario
from .sensitivity import run_sweep

__all__ = [
    "BridgeModel",
    "ConfigError",
    "CONDITIONS",
    "DAMAGE_TYPE_NAMES",
    "DEFAULT_DAMAGE_TYPE",
    "DEFAULT_LOAD_CASE",
    "LOAD_CASE_NAMES",
    "NO_DAMAGE",
    "LoadCaseConfig",
    "Scenario",
    "SignalTrial",
    "SimulationConfig",
    "__version__",
    "bridge_state_for",
    "build_bridge_model",
    "extract_features",
    "generate_dataset",
    "generate_scenario",
    "load_config",
    "run_sweep",
    "simulate_trial",
    "validate_batch_payload",
    "write_dataset",
]
