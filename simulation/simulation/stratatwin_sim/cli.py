"""Command-line interface for the Phase 1A virtual bridge simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from .bridge_model import build_bridge_model
from .config import (
    DEFAULT_DAMAGE_TYPE,
    DEFAULT_LOAD_CASE,
    DAMAGE_TYPE_NAMES,
    LOAD_CASE_NAMES,
    ConfigError,
    SimulationConfig,
    load_config,
)
from .export import write_dataset, write_pair2_csv, pair2_filename
from .features import extract_features
from .response import CONDITIONS
from .scenarios import build_scenario_model, generate_dataset
from .sensitivity import render_markdown, run_sweep, write_sweep_csv
from .visualize import generate_visuals


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PACKAGE_ROOT / "data"
DEFAULT_FIGURE_DIR = PACKAGE_ROOT / "docs" / "figures"
DEFAULT_SENSITIVITY_MD = PACKAGE_ROOT / "docs" / "sensitivity-analysis.md"
DEFAULT_SENSITIVITY_CSV = PACKAGE_ROOT / "data" / "sensitivity.csv"


def _load(path: str) -> SimulationConfig:
    try:
        return load_config(path)
    except ConfigError as exc:
        raise SystemExit(f"configuration error: {exc}") from exc


def _model_summary(config: SimulationConfig, damage_type: str | None = None) -> str:
    profile_name = damage_type or config.damage.type
    profile = config.damage.profile_for(profile_name)
    healthy = build_bridge_model(config, apply_damage=False)
    changed = build_bridge_model(
        config, apply_damage=True, damage_type=profile_name
    )
    lines = [
        "Structural natural frequencies (traffic mass excluded)",
        f"  damage type: {profile_name}",
        f"  profile: {profile.description}",
        f"  damaged bays: {profile.damaged_bays} "
        f"(stiffness reduction {profile.stiffness_reduction:.0%})",
        "  healthy: " + ", ".join(f"{f:.3f}" for f in healthy.natural_frequencies_hz) + " Hz",
        "  changed: " + ", ".join(f"{f:.3f}" for f in changed.natural_frequencies_hz) + " Hz",
        "  first-mode shift: "
        f"{(changed.natural_frequencies_hz[0] - healthy.natural_frequencies_hz[0]):+.3f} Hz "
        f"({(changed.natural_frequencies_hz[0] / healthy.natural_frequencies_hz[0] - 1.0) * 100.0:+.2f} %)",
        "",
        "Traffic load cases (added mass shifts both conditions)",
    ]
    for case in config.load_cases:
        h = build_scenario_model(config, "healthy", case.name)
        c = build_scenario_model(config, "changed_stiffness", case.name, profile_name)
        target = (
            case.target_rms_acceleration
            if case.target_rms_acceleration is not None
            else config.acquisition.target_rms_acceleration
        )
        lines.append(
            f"  {case.name:<15} mass +{case.added_mass_ratio:>4.0%}  "
            f"target RMS {target:>5.2f}  "
            f"f1 {h.natural_frequencies_hz[0]:6.3f} -> {c.natural_frequencies_hz[0]:6.3f} Hz  "
            f"({(c.natural_frequencies_hz[0] / h.natural_frequencies_hz[0] - 1.0) * 100.0:+.2f} %)"
        )
    return "\n".join(lines)


def command_model(args: argparse.Namespace) -> int:
    config = _load(args.config)
    print(_model_summary(config, args.damage_type))
    return 0


def command_generate(args: argparse.Namespace) -> int:
    config = _load(args.config)
    load_cases = args.load_cases
    damage_type = args.damage_type
    scenarios = generate_dataset(config, load_cases, damage_type=damage_type)
    manifest = write_dataset(
        scenarios,
        config,
        args.out,
        write_csv=not args.no_csv,
        write_jsonl=not args.no_jsonl,
    )

    if args.pair2_dir:
        selected = args.pair2_load_case
        if selected not in scenarios["healthy"]:
            raise SystemExit(
                f"Pair 2 export load case {selected!r} was not generated; "
                f"choose one of {sorted(scenarios['healthy'])}"
            )
        destination = Path(args.pair2_dir)
        destination.mkdir(parents=True, exist_ok=True)
        for condition in CONDITIONS:
            for trial in scenarios[condition][selected].trials:
                write_pair2_csv(
                    trial, destination / pair2_filename(trial.condition, trial.trial)
                )

    print(_model_summary(config))
    print(f"Wrote {len(manifest['files'])} trial records to {Path(args.out).resolve()}")
    if args.pair2_dir:
        print(
            f"Also wrote Pair 2 CSV files for {args.pair2_load_case!r} to "
            f"{Path(args.pair2_dir).resolve()}"
        )
    return 0


def command_sweep(args: argparse.Namespace) -> int:
    config = _load(args.config)
    rows = run_sweep(
        config,
        reductions=args.reductions,
        mass_scales=args.mass_scales,
        load_case=args.load_case,
        damage_type=args.damage_type,
    )
    markdown = render_markdown(rows, config, args.load_case)
    md_path = Path(args.out_md)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(markdown, encoding="utf-8")
    csv_path = write_sweep_csv(rows, args.out_csv)
    print(f"Wrote sensitivity report to {md_path.resolve()}")
    print(f"Wrote sensitivity data to {csv_path.resolve()}")
    return 0


def command_visualize(args: argparse.Namespace) -> int:
    config = _load(args.config)
    written = generate_visuals(
        config,
        args.out_dir,
        include_animation=not args.no_animation,
        load_case=args.load_case,
        damage_type=args.damage_type,
    )
    for path in written:
        print(f"Wrote {path.resolve()}")
    return 0


def _baseline(feature_rows: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    baseline: dict[str, dict[str, float]] = {}
    for key in feature_rows[0]:
        values = np.array([row[key] for row in feature_rows], dtype=float)
        baseline[key] = {
            "mean": float(np.mean(values)),
            "std": float(np.std(values, ddof=1)),
        }
    return baseline


def _flagged(
    features: dict[str, float], baseline: dict[str, dict[str, float]]
) -> list[str]:
    flagged = []
    for key, value in features.items():
        mean = baseline[key]["mean"]
        std = baseline[key]["std"]
        if std <= 1e-9:
            outside = not np.isclose(value, mean, atol=1e-6, rtol=0)
        else:
            outside = abs((value - mean) / std) > 3.0
        if outside:
            flagged.append(key)
    return flagged


def command_verify(args: argparse.Namespace) -> int:
    """Run a Pair-2-style baseline check for each traffic load case.

    A global baseline would be wrong here: heavy traffic lowers the measured
    frequency even for a healthy bridge.  The check therefore builds a healthy
    baseline *inside each load case* and only then compares changed-stiffness
    trials against it.
    """

    config = _load(args.config)
    load_cases = args.load_cases or [case.name for case in config.load_cases]
    damage_type = args.damage_type
    scenarios = generate_dataset(config, load_cases, damage_type=damage_type)
    axis = config.acquisition.primary_axis
    fs = config.acquisition.sampling_rate_hz

    failures = 0
    for load_case in load_cases:
        case = config.load_case(load_case)
        print(f"=== {load_case} (added mass +{case.added_mass_ratio:.0%}) ===")
        healthy_features = [
            extract_features(trial.axes[axis], fs)
            for trial in scenarios["healthy"][load_case].trials
        ]
        baseline = _baseline(healthy_features)
        for key, stats in baseline.items():
            print(f"  baseline {key}: mean={stats['mean']:.6g} std={stats['std']:.3g}")

        for condition in CONDITIONS:
            expected = "NORMAL" if condition == "healthy" else "POTENTIAL_ANOMALY"
            for trial in scenarios[condition][load_case].trials:
                features = extract_features(trial.axes[axis], fs)
                flagged = _flagged(features, baseline)
                status = "POTENTIAL_ANOMALY" if flagged else "NORMAL"
                ok = status == expected
                failures += 0 if ok else 1
                print(
                    f"  {condition:<18} trial {trial.trial}: "
                    f"dominant={features['dominant_frequency_hz']:.2f} Hz "
                    f"status={status:<17} {'OK' if ok else 'UNEXPECTED'}"
                    + (f" flagged={','.join(flagged)}" if flagged else "")
                )
        print()

    if failures:
        print(f"VERIFY FAILED: {failures} trial(s) did not match the expected status.")
        return 1
    print(
        "VERIFY OK: within every load case, healthy trials are NORMAL and "
        "changed-stiffness trials are POTENTIAL_ANOMALY."
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stratatwin_sim",
        description="StrataTwin Phase 1A virtual bridge simulation.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    model = sub.add_parser("model", help="print natural frequencies per load case")
    model.add_argument("--config", required=True)
    model.add_argument(
        "--damage-type",
        choices=DAMAGE_TYPE_NAMES,
        default=DEFAULT_DAMAGE_TYPE,
        help="damage profile to show (default: changed_stiffness)",
    )
    model.set_defaults(func=command_model)

    generate = sub.add_parser(
        "generate", help="generate the condition × traffic-load-case dataset"
    )
    generate.add_argument("--config", required=True)
    generate.add_argument(
        "--out",
        default=str(DEFAULT_DATA_DIR / "default"),
        help="dataset output directory",
    )
    generate.add_argument(
        "--load-cases",
        nargs="+",
        choices=LOAD_CASE_NAMES,
        default=None,
        help="subset of load cases to generate (default: all)",
    )
    generate.add_argument(
        "--pair2-dir",
        default=None,
        help="optional flat directory for Pair 2 CSV files from one load case",
    )
    generate.add_argument(
        "--pair2-load-case",
        choices=LOAD_CASE_NAMES,
        default=DEFAULT_LOAD_CASE,
        help="load case copied to --pair2-dir (default: normal_traffic)",
    )
    generate.add_argument("--no-csv", action="store_true", help="skip Pair 2 CSV export")
    generate.add_argument("--no-jsonl", action="store_true", help="skip backend batch JSONL export")
    generate.add_argument(
        "--damage-type",
        choices=DAMAGE_TYPE_NAMES,
        default=DEFAULT_DAMAGE_TYPE,
        help="damage profile to generate (default: changed_stiffness)",
    )
    generate.set_defaults(func=command_generate)

    sweep = sub.add_parser("sweep", help="run the parameter sensitivity analysis")
    sweep.add_argument("--config", required=True)
    sweep.add_argument("--out-md", default=str(DEFAULT_SENSITIVITY_MD))
    sweep.add_argument("--out-csv", default=str(DEFAULT_SENSITIVITY_CSV))
    sweep.add_argument(
        "--reductions",
        type=float,
        nargs="+",
        default=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
    )
    sweep.add_argument("--mass-scales", type=float, nargs="+", default=[0.8, 1.0, 1.2])
    sweep.add_argument(
        "--load-case",
        choices=LOAD_CASE_NAMES,
        default=DEFAULT_LOAD_CASE,
        help="load case whose target RMS/band is used for the sweep",
    )
    sweep.add_argument(
        "--damage-type",
        choices=DAMAGE_TYPE_NAMES,
        default=DEFAULT_DAMAGE_TYPE,
        help="damage profile swept (default: changed_stiffness)",
    )
    sweep.set_defaults(func=command_sweep)

    visualize = sub.add_parser(
        "visualize",
        help="render geometry, mode shapes, response plots and an animation",
    )
    visualize.add_argument("--config", required=True)
    visualize.add_argument(
        "--out-dir",
        default=str(DEFAULT_FIGURE_DIR),
        help="directory for the rendered PNG/GIF figures",
    )
    visualize.add_argument(
        "--load-case",
        choices=LOAD_CASE_NAMES,
        default=DEFAULT_LOAD_CASE,
        help="load case used by the slow-motion animation",
    )
    visualize.add_argument(
        "--no-animation",
        action="store_true",
        help="skip the animated GIF (useful on machines without Pillow)",
    )
    visualize.add_argument(
        "--damage-type",
        choices=DAMAGE_TYPE_NAMES,
        default=DEFAULT_DAMAGE_TYPE,
        help="damage profile rendered in the figures (default: changed_stiffness)",
    )
    visualize.set_defaults(func=command_visualize)

    verify = sub.add_parser(
        "verify",
        help="check healthy/changed separability inside each traffic load case",
    )
    verify.add_argument("--config", required=True)
    verify.add_argument(
        "--load-cases",
        nargs="+",
        choices=LOAD_CASE_NAMES,
        default=None,
        help="subset of load cases to verify (default: all)",
    )
    verify.add_argument(
        "--damage-type",
        choices=DAMAGE_TYPE_NAMES,
        default=DEFAULT_DAMAGE_TYPE,
        help="damage profile verified (default: changed_stiffness)",
    )
    verify.set_defaults(func=command_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
