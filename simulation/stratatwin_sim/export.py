"""Export simulated signals to the formats consumed by the other workstreams.

Two contracts are supported:

1. Pair 2 (signal processing): one CSV per trial with the columns
   ``timestamp, acceleration_x, acceleration_y, acceleration_z, condition, trial``
   on a uniform time grid.
2. Pair 4 (backend telemetry): newline-delimited JSON batches matching the
   backend's ``VibrationBatchPayload`` contract.

The ``condition`` column stays binary (``healthy`` / ``changed_stiffness``) so
Pair 2's existing loader keeps working.  The explicit damage type is carried in
an extra trailing ``damage_type`` column, in the trial metadata, in the manifest
and in the backend ``session_id`` — the backend payload schema itself has no
free field for it.

The exporter deliberately validates every batch before writing it, so a dataset
that passes here is accepted by the backend schema.
"""

from __future__ import annotations

import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .config import DEFAULT_DAMAGE_TYPE, NO_DAMAGE, SimulationConfig
from .response import SignalTrial, trial_seed


CSV_COLUMNS = [
    "timestamp",
    "acceleration_x",
    "acceleration_y",
    "acceleration_z",
    "condition",
    "trial",
    "load_case",
    "damage_type",
]

BRIDGE_STATES = {"HEALTHY", "NORMAL_LOAD", "WARNING_STRESS", "CRITICAL_ANOMALY"}
SOURCES = {"simulation", "physical"}


class ExportError(ValueError):
    """Raised when generated data does not satisfy an output contract."""


def pair2_filename(condition: str, trial: int) -> str:
    """Pair 2's glob-compatible filename.

    The load case is encoded in the directory, not the filename, so the existing
    ``healthy_trial_*.csv`` / ``changed_stiffness_trial_*.csv`` globs keep
    working when a single load case is exported.  Explicit damage types reuse
    the same ``changed_stiffness`` filenames and are separated by directory
    instead.
    """

    return f"{condition}_trial_{trial}.csv"


def write_pair2_csv(trial: SignalTrial, path: str | Path) -> Path:
    """Write one trial in the exact CSV layout expected by Pair 2."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    time_s = trial.time_s
    x = trial.axes["x"]
    y = trial.axes["y"]
    z = trial.axes["z"]
    if not (len(time_s) == len(x) == len(y) == len(z)):
        raise ExportError("time and axis arrays must have equal length")
    if len(time_s) < 16:
        raise ExportError("a Pair 2 CSV trial must contain at least 16 samples")

    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        for i in range(len(time_s)):
            writer.writerow(
                [
                    f"{time_s[i]:.6f}",
                    f"{x[i]:.9f}",
                    f"{y[i]:.9f}",
                    f"{z[i]:.9f}",
                    trial.condition,
                    trial.trial,
                    trial.load_case,
                    trial.damage_type,
                ]
            )
    return destination


def _label(text: str) -> str:
    return text.upper().replace("_", "-")


def _session_id(config: SimulationConfig, trial: SignalTrial) -> str:
    session = (
        f"{config.dataset.session_prefix}-{_label(trial.load_case)}-"
        f"{_label(trial.condition)}"
    )
    damage_type = trial.damage_type or DEFAULT_DAMAGE_TYPE
    if trial.condition != "healthy" and damage_type != DEFAULT_DAMAGE_TYPE:
        # Explicit damage type is appended so the default session ids stay
        # byte-identical with earlier datasets.
        session += f"-{_label(damage_type)}"
    return f"{session}-T{trial.trial:02d}"


def build_batch_payloads(
    trial: SignalTrial,
    config: SimulationConfig,
) -> list[dict[str, Any]]:
    """Split one trial into backend-compatible batch payloads."""

    fs = float(config.acquisition.sampling_rate_hz)
    batch_size = int(config.dataset.batch_samples)
    n = len(trial.time_s)
    session_id = _session_id(config, trial)
    payloads: list[dict[str, Any]] = []

    sequence = 0
    for start in range(0, n, batch_size):
        stop = min(start + batch_size, n)
        sequence += 1
        readings = [
            {
                "x": round(float(trial.axes["x"][i]), 9),
                "y": round(float(trial.axes["y"][i]), 9),
                "z": round(float(trial.axes["z"][i]), 9),
            }
            for i in range(start, stop)
        ]
        payload = {
            "device_id": config.dataset.device_id,
            "sensor": config.dataset.sensor_id,
            "session_id": session_id,
            "sequence": sequence,
            "timestamp": int(round(start / fs * 1000.0)),
            "sampling_rate_hz": fs,
            "bridge_state": trial.metadata["bridge_state"],
            "source": "simulation",
            "sample_count": len(readings),
            "readings": readings,
        }
        validate_batch_payload(payload)
        payloads.append(payload)

    return payloads


def validate_batch_payload(payload: dict[str, Any]) -> None:
    """Validate a batch against the backend ``VibrationBatchPayload`` rules."""

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ExportError(message)

    for key in (
        "device_id",
        "session_id",
        "sequence",
        "timestamp",
        "sampling_rate_hz",
        "bridge_state",
        "readings",
    ):
        require(key in payload, f"batch is missing required field {key!r}")

    sensor_key = "sensor" if "sensor" in payload else "sensor_id"
    require(sensor_key in payload, "batch is missing 'sensor'/'sensor_id'")

    for key in ("device_id", sensor_key, "session_id"):
        value = payload[key]
        require(isinstance(value, str) and value.strip() != "", f"{key} must be a non-empty string")

    sequence = payload["sequence"]
    require(isinstance(sequence, int) and not isinstance(sequence, bool), "sequence must be an integer")
    require(1 <= sequence <= 4294967295, "sequence must be in [1, 2^32-1]")

    timestamp = payload["timestamp"]
    require(isinstance(timestamp, int) and not isinstance(timestamp, bool), "timestamp must be an integer")
    require(0 <= timestamp <= 4294967295, "timestamp must be in [0, 2^32-1]")

    rate = payload["sampling_rate_hz"]
    require(isinstance(rate, (int, float)) and not isinstance(rate, bool), "sampling_rate_hz must be numeric")
    require(math.isfinite(rate) and 0 < rate <= 10000, "sampling_rate_hz must be in (0, 10000]")

    require(payload["bridge_state"] in BRIDGE_STATES, "invalid bridge_state")
    source = payload.get("source")
    if source is not None:
        require(source in SOURCES, "source must be 'simulation' or 'physical'")

    readings = payload["readings"]
    require(isinstance(readings, list) and 1 <= len(readings) <= 4096, "readings must contain 1..4096 samples")

    if "sample_count" in payload and payload["sample_count"] is not None:
        require(
            payload["sample_count"] == len(readings),
            "sample_count must equal the number of readings",
        )

    for reading in readings:
        require(set(reading) == {"x", "y", "z"}, "each reading must contain exactly x, y, z")
        for axis in ("x", "y", "z"):
            value = reading[axis]
            require(
                isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value),
                f"reading {axis} must be a finite number",
            )


def write_batches_jsonl(
    trial: SignalTrial,
    config: SimulationConfig,
    path: str | Path,
) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payloads = build_batch_payloads(trial, config)
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        for payload in payloads:
            handle.write(json.dumps(payload, separators=(",", ":")) + "\n")
    return destination


def write_dataset(
    scenarios: dict[str, dict[str, Any]],
    config: SimulationConfig,
    output_dir: str | Path,
    *,
    write_csv: bool = True,
    write_jsonl: bool = True,
) -> dict[str, Any]:
    """Write the full condition × load-case dataset and return a manifest.

    Files are grouped by load case so Pair 2's existing filename globs work
    unchanged inside each folder::

        csv/no_traffic/healthy_trial_1.csv
        csv/normal_traffic/healthy_trial_1.csv
        ...

    The dataset covers exactly one damage type; generate one dataset per damage
    type into separate directories when several are needed.  Filenames stay
    ``changed_stiffness_trial_*.csv`` even for explicit damage types, so the
    directory carries the damage identity.
    """

    root = Path(output_dir)
    csv_dir = root / "csv"
    batch_dir = root / "batches"
    csv_dir.mkdir(parents=True, exist_ok=True)
    batch_dir.mkdir(parents=True, exist_ok=True)

    files: list[dict[str, Any]] = []
    damage_types: set[str] = set()
    for condition, by_load_case in scenarios.items():
        for load_case, scenario in by_load_case.items():
            for trial in scenario.trials:
                damage_type = trial.damage_type
                if damage_type and damage_type != NO_DAMAGE:
                    damage_types.add(damage_type)
                entry: dict[str, Any] = {
                    "condition": condition,
                    "load_case": load_case,
                    "trial": trial.trial,
                    "seed": trial.metadata.get(
                        "seed",
                        trial_seed(config, condition, trial.trial, load_case),
                    ),
                    "damage_type": damage_type,
                    "sample_count": int(len(trial.time_s)),
                    "sampling_rate_hz": float(config.acquisition.sampling_rate_hz),
                    "target_rms_acceleration": trial.metadata["target_rms_acceleration"],
                    "added_mass_ratio": trial.metadata["added_mass_ratio"],
                    "natural_frequencies_hz": trial.metadata["natural_frequencies_hz"],
                    "bridge_state": trial.metadata["bridge_state"],
                }
                if write_csv:
                    csv_path = write_pair2_csv(
                        trial,
                        csv_dir / load_case / pair2_filename(condition, trial.trial),
                    )
                    entry["csv"] = str(csv_path.relative_to(root)).replace("\\", "/")
                if write_jsonl:
                    jsonl_path = write_batches_jsonl(
                        trial,
                        config,
                        batch_dir / load_case / f"{condition}_trial_{trial.trial}.jsonl",
                    )
                    entry["batches"] = str(jsonl_path.relative_to(root)).replace("\\", "/")
                files.append(entry)

    manifest = {
        "schema_version": "phase1a-1.2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_type": "SIMULATION",
        "note": (
            "Synthetic reduced-order simulation data. NOT physical measurements "
            "and NOT a validated finite-element analysis. Damage types are "
            "local bending-stiffness proxies, not validated physical crack, "
            "bolt or cut-out models."
        ),
        "load_cases": list(next(iter(scenarios.values())).keys()) if scenarios else [],
        "damage_types": sorted(damage_types),
        "config": config.to_dict(),
        "files": files,
    }
    manifest_path = root / "metadata.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    return manifest


def iter_trials(scenarios: Iterable[Any]) -> Iterable[SignalTrial]:
    for scenario in scenarios:
        if hasattr(scenario, "trials"):
            yield from scenario.trials
            continue
        yield from iter_trials(scenario.values())
