from pathlib import Path
import json
import logging

import matplotlib.pyplot as plt
import pandas as pd

from preprocessing import load_signal, preprocess_signal
from fft_psd_analysis import calculate_fft, calculate_psd
from feature_extraction import extract_features
from baseline import (
    build_healthy_baseline,
    evaluate_features,
    leave_one_out_validation,
)
from errors import InsufficientDataError, InsufficientSignalError, InvalidDataError


ROOT = Path(__file__).parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
DEFAULT_Z_THRESHOLD = 3.0
DEFAULT_SAMPLING_INTERVAL_RTOL = 0.01
DEFAULT_SAMPLING_INTERVAL_ATOL = 1e-9
FEATURE_NAMES = (
    "dominant_frequency_hz",
    "peak_magnitude",
    "rms",
    "band_power_5_20_hz",
)
VALID_CONDITIONS = {"healthy", "changed_stiffness"}
logger = logging.getLogger(__name__)


def analyze_file(
    path,
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    minimum_signal_rms=None,
    sampling_interval_rtol=DEFAULT_SAMPLING_INTERVAL_RTOL,
    sampling_interval_atol=DEFAULT_SAMPLING_INTERVAL_ATOL,
):
    time, raw_signal, fs = load_signal(
        path,
        axis=axis,
        minimum_samples=minimum_samples,
        minimum_duration_seconds=minimum_duration_seconds,
        target_frequency_resolution_hz=target_frequency_resolution_hz,
        sampling_interval_rtol=sampling_interval_rtol,
        sampling_interval_atol=sampling_interval_atol,
    )
    signal = preprocess_signal(raw_signal)
    features = extract_features(
        signal,
        fs,
        axis=axis,
        minimum_signal_rms=minimum_signal_rms,
    )
    return time, signal, fs, features


def _sampling_metadata(time, sampling_rate_hz):
    sample_count = len(time)
    welch_nperseg = min(1024, sample_count)
    return {
        "sample_count": sample_count,
        "measurement_duration_seconds": float(time[-1] - time[0]),
        "fft_frequency_resolution_hz": float(sampling_rate_hz / sample_count),
        "welch_nperseg": welch_nperseg,
        "welch_frequency_resolution_hz": float(
            sampling_rate_hz / welch_nperseg
        ),
    }


def _null_features(rms=None):
    return {
        "dominant_frequency_hz": None,
        "peak_magnitude": None,
        "rms": rms,
        "band_power_5_20_hz": None,
    }


def _condition_for_file(path):
    name = path.stem.lower()
    if "changed_stiffness" in name:
        return "changed_stiffness"
    if "healthy" in name:
        return "healthy"

    try:
        conditions = pd.read_csv(path, usecols=["condition"])["condition"]
    except (
        ValueError,
        KeyError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        OSError,
    ):
        return None

    unique_conditions = {
        str(value).strip().lower()
        for value in conditions.dropna().unique()
    }
    if len(unique_conditions) == 1:
        condition = unique_conditions.pop()
        return condition if condition in VALID_CONDITIONS else None
    return None


def _analyze_record(
    path,
    source,
    condition,
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    minimum_signal_rms=None,
    sampling_interval_rtol=DEFAULT_SAMPLING_INTERVAL_RTOL,
    sampling_interval_atol=DEFAULT_SAMPLING_INTERVAL_ATOL,
):
    try:
        time, signal, fs, features = analyze_file(
            path,
            axis=axis,
            minimum_samples=minimum_samples,
            minimum_duration_seconds=minimum_duration_seconds,
            target_frequency_resolution_hz=target_frequency_resolution_hz,
            minimum_signal_rms=minimum_signal_rms,
            sampling_interval_rtol=sampling_interval_rtol,
            sampling_interval_atol=sampling_interval_atol,
        )
        return {
            "path": path,
            "source": source,
            "condition": condition,
            "axis": axis,
            "signal": signal,
            "sampling_rate_hz": fs,
            "sampling": _sampling_metadata(time, fs),
            "features": features,
            "status": "OK",
            "error": None,
        }
    except InsufficientSignalError as exc:
        return {
            "path": path,
            "source": source,
            "condition": condition,
            "axis": axis,
            "signal": None,
            "sampling_rate_hz": exc.sampling_rate_hz,
            "sampling": {
                "sample_count": exc.sample_count,
                "measurement_duration_seconds": (
                    (exc.sample_count - 1) / exc.sampling_rate_hz
                ),
                "fft_frequency_resolution_hz": (
                    exc.sampling_rate_hz / exc.sample_count
                ),
            },
            "features": _null_features(rms=exc.signal_rms),
            "status": "INSUFFICIENT_SIGNAL",
            "error": str(exc),
        }
    except InsufficientDataError as exc:
        return {
            "path": path,
            "source": source,
            "condition": condition,
            "axis": axis,
            "signal": None,
            "sampling_rate_hz": None,
            "sampling": None,
            "features": _null_features(),
            "status": "INSUFFICIENT_DATA",
            "error": str(exc),
        }
    except InvalidDataError as exc:
        return {
            "path": path,
            "source": source,
            "condition": condition,
            "axis": axis,
            "signal": None,
            "sampling_rate_hz": None,
            "sampling": None,
            "features": _null_features(),
            "status": "INVALID_DATA",
            "error": str(exc),
        }
    except Exception as exc:
        logger.exception(
            "Unexpected signal processing failure for %s",
            path,
            extra={"event": "processing_error", "file": str(path), "axis": axis},
        )
        return {
            "path": path,
            "source": source,
            "condition": condition,
            "axis": axis,
            "signal": None,
            "sampling_rate_hz": None,
            "sampling": None,
            "features": _null_features(),
            "status": "PROCESSING_ERROR",
            "error": str(exc),
        }


def _plot_analysis(record, results_dir):
    signal = record["signal"]
    fs = record["sampling_rate_hz"]
    path = record["path"]

    f_fft, a_fft = calculate_fft(signal, fs)
    f_psd, p_psd = calculate_psd(signal, fs)

    fig, ax = plt.subplots()
    ax.plot(f_fft, a_fft)
    ax.set_xlim(0, 40)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Amplitude (signal units unspecified)")
    ax.set_title(f"FFT - {path.stem} ({record['source']}, axis {record['axis']})")
    fig.tight_layout()
    fig.savefig(results_dir / f"{path.stem}_fft.png")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.semilogy(f_psd, p_psd)
    ax.set_xlim(0, 40)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("PSD (signal-unit²/Hz; units unspecified)")
    ax.set_title(f"PSD - {path.stem} ({record['source']}, axis {record['axis']})")
    fig.tight_layout()
    fig.savefig(results_dir / f"{path.stem}_psd.png")
    plt.close(fig)


def _result_from_record(record, baseline, loo_fold=None):
    path = record["path"]
    source = record["source"]
    features = record["features"]

    if record["status"] != "OK":
        return {
            "file": path.name,
            "source": source,
            "data_type": source.upper(),
            "condition": record["condition"],
            "axis": record["axis"],
            "status": record["status"],
            "sampling_rate_hz": record["sampling_rate_hz"],
            "sampling": record["sampling"],
            "features": record["features"],
            "error": record["error"],
        }

    if loo_fold is not None:
        outcome = loo_fold
        baseline_metadata = loo_fold["baseline"]
        validation = {
            "strategy": "leave_one_out",
            "validation_trial": loo_fold["validation_trial"],
            "training_trials": loo_fold["training_trials"],
            "training_trial_count": loo_fold["training_trial_count"],
        }
    elif record["condition"] == "healthy":
        if baseline is None:
            outcome = {
                "status": "BASELINE_UNAVAILABLE",
                "baseline_source": None,
                "baseline_comparison": {},
                "flagged_features": [],
            }
            baseline_metadata = None
            validation = None
        else:
            outcome = {
                "status": "TRAINING_ONLY",
                "baseline_source": baseline["source"],
                "baseline_comparison": {},
                "flagged_features": [],
            }
            baseline_metadata = baseline
            validation = {
                "strategy": "not_evaluated_training_trial",
                "reason": (
                    "Fewer than three valid healthy trials are available for "
                    "leave-one-out evaluation with at least two training trials."
                ),
            }
    else:
        outcome = evaluate_features(
            features,
            source=source,
            baseline=baseline,
            axis=record["axis"],
            z_threshold=DEFAULT_Z_THRESHOLD,
        )
        baseline_metadata = baseline
        validation = None

    result = {
        "file": path.name,
        "source": source,
        "data_type": source.upper(),
        "condition": record["condition"],
        "axis": record["axis"],
        "status": outcome["status"],
        "sampling_rate_hz": record["sampling_rate_hz"],
        "sampling": record["sampling"],
        "flagged_features": outcome["flagged_features"],
        "features": features,
        "baseline_source": outcome["baseline_source"],
        "baseline_comparison": outcome["baseline_comparison"],
        "baseline_metadata": baseline_metadata,
    }
    if validation is not None:
        result["validation"] = validation
    return result


def run_pipeline(
    data_dir=DATA,
    results_dir=RESULTS,
    make_plots=True,
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    minimum_signal_rms=None,
    sampling_interval_rtol=DEFAULT_SAMPLING_INTERVAL_RTOL,
    sampling_interval_atol=DEFAULT_SAMPLING_INTERVAL_ATOL,
):
    if axis not in ("x", "y", "z"):
        raise ValueError("axis must be one of x, y, or z.")

    data_dir = Path(data_dir)
    results_dir = Path(results_dir)
    healthy_files = sorted(data_dir.glob("healthy_trial_*.csv"))
    changed_files = sorted(data_dir.glob("changed_stiffness_trial_*.csv"))
    physical_files = sorted(data_dir.glob("physical_*.csv"))

    if len(healthy_files) < 2 or not changed_files:
        raise RuntimeError(
            "At least two healthy and one changed-stiffness simulation trials "
            "are required for the synthetic demonstration. Run signal_generator.py first."
        )

    records = [
        _analyze_record(
            path,
            "simulation",
            "healthy",
            axis=axis,
            minimum_samples=minimum_samples,
            minimum_duration_seconds=minimum_duration_seconds,
            target_frequency_resolution_hz=target_frequency_resolution_hz,
            minimum_signal_rms=minimum_signal_rms,
            sampling_interval_rtol=sampling_interval_rtol,
            sampling_interval_atol=sampling_interval_atol,
        )
        for path in healthy_files
    ]
    records.extend(
        _analyze_record(
            path,
            "simulation",
            "changed_stiffness",
            axis=axis,
            minimum_samples=minimum_samples,
            minimum_duration_seconds=minimum_duration_seconds,
            target_frequency_resolution_hz=target_frequency_resolution_hz,
            minimum_signal_rms=minimum_signal_rms,
            sampling_interval_rtol=sampling_interval_rtol,
            sampling_interval_atol=sampling_interval_atol,
        )
        for path in changed_files
    )
    records.extend(
        _analyze_record(
            path,
            "physical",
            _condition_for_file(path),
            axis=axis,
            minimum_samples=minimum_samples,
            minimum_duration_seconds=minimum_duration_seconds,
            target_frequency_resolution_hz=target_frequency_resolution_hz,
            minimum_signal_rms=minimum_signal_rms,
            sampling_interval_rtol=sampling_interval_rtol,
            sampling_interval_atol=sampling_interval_atol,
        )
        for path in physical_files
    )

    valid_healthy_by_source = {
        source: [
            record for record in records
            if record["source"] == source
            and record["condition"] == "healthy"
            and record["status"] == "OK"
        ]
        for source in ("simulation", "physical")
    }

    baselines = {}
    for source, healthy_records in valid_healthy_by_source.items():
        if len(healthy_records) < 2:
            continue
        baselines[source] = build_healthy_baseline(
            [record["features"] for record in healthy_records],
            source=source,
            axis=axis,
            training_trials=[record["path"].name for record in healthy_records],
            validation_strategy=(
                "leave_one_out_for_healthy_trials; "
                "full_healthy_training_set_for_non_healthy_trials"
            ),
            creation_parameters={
                "z_threshold": DEFAULT_Z_THRESHOLD,
                "zero_standard_deviation_tolerance": 1e-9,
                "zero_standard_deviation_absolute_tolerance": 1e-6,
            },
        )

    loo_folds_by_source = {}
    for source, healthy_records in valid_healthy_by_source.items():
        if len(healthy_records) < 3:
            loo_folds_by_source[source] = []
            continue
        loo_folds_by_source[source] = leave_one_out_validation(
            [record["features"] for record in healthy_records],
            [record["path"].name for record in healthy_records],
            source=source,
            axis=axis,
            z_threshold=DEFAULT_Z_THRESHOLD,
        )

    loo_by_trial = {
        fold["validation_trial"]: fold
        for folds in loo_folds_by_source.values()
        for fold in folds
    }

    results = []
    for record in records:
        if record["status"] == "OK" and make_plots:
            results_dir.mkdir(parents=True, exist_ok=True)
            _plot_analysis(record, results_dir)
        results.append(
            _result_from_record(
                record,
                baseline=baselines.get(record["source"]),
                loo_fold=loo_by_trial.get(record["path"].name),
            )
        )

    validation_summary = {}
    for source, healthy_records in valid_healthy_by_source.items():
        folds = loo_folds_by_source[source]
        validation_summary[source] = {
            "strategy": (
                "leave_one_out"
                if folds
                else "unavailable_fewer_than_three_valid_healthy_trials"
            ),
            "validation_trial_count": len(folds),
            "training_trial_count_per_fold": (
                len(healthy_records) - 1 if folds else 0
            ),
            "validation_trials": [
                {
                    "trial": fold["validation_trial"],
                    "training_trials": fold["training_trials"],
                    "status": fold["status"],
                }
                for fold in folds
            ],
        }

    output = {
        "note": (
            "Simulation results are illustrative synthetic demonstrations only, "
            "not evidence of real-bridge performance. Physical data is compared "
            "only with a physical healthy baseline."
        ),
        "synthetic_parameters": {
            "healthy_frequency_hz": 10.0,
            "changed_stiffness_frequency_hz": 8.5,
            "interpretation": (
                "Illustrative signal-generator assumptions, not experimentally "
                "verified bridge behavior."
            ),
        },
        "analysis_configuration": {
            "axis": axis,
            "minimum_samples": minimum_samples,
            "minimum_duration_seconds": minimum_duration_seconds,
            "target_frequency_resolution_hz": target_frequency_resolution_hz,
            "sampling_interval_rtol": sampling_interval_rtol,
            "sampling_interval_atol": sampling_interval_atol,
            "minimum_signal_rms": minimum_signal_rms,
            "minimum_signal_rms_note": (
                "No measurement-unit threshold is assumed when null; only "
                "floating-point-level zero energy is rejected."
            ),
            "minimum_sample_requirement_note": (
                "Two is only the mathematical minimum for FFT input. "
                "Configured duration/resolution constraints and the 5–20 Hz "
                "Welch band-bin requirement may require more samples; no "
                "bridge-monitoring minimum is scientifically validated."
            ),
        },
        "baselines": baselines,
        "baseline": baselines.get("simulation"),
        "validation": validation_summary,
        "results": results,
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    with open(results_dir / "analysis_results.json", "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2)
    return output


def main(
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    minimum_signal_rms=None,
):
    output = run_pipeline(
        axis=axis,
        minimum_samples=minimum_samples,
        minimum_duration_seconds=minimum_duration_seconds,
        target_frequency_resolution_hz=target_frequency_resolution_hz,
        minimum_signal_rms=minimum_signal_rms,
    )
    print(f"Analysis complete. Results saved in: {RESULTS}")
    return output


if __name__ == "__main__":
    main()
