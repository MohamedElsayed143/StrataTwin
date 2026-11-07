from pathlib import Path
import json
import matplotlib.pyplot as plt

from preprocessing import load_signal, preprocess_signal
from fft_psd_analysis import calculate_fft, calculate_psd
from feature_extraction import extract_features
from baseline import build_healthy_baseline, compare_with_baseline
from anomaly_detection import determine_status

ROOT = Path(__file__).parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

def analyze_file(path):
    time, raw_signal, fs = load_signal(path)
    signal = preprocess_signal(raw_signal)
    features = extract_features(signal, fs)
    return time, signal, fs, features


def main():
    healthy_files = sorted(DATA.glob("healthy_trial_*.csv"))
    changed_files = sorted(DATA.glob("changed_stiffness_trial_*.csv"))
    physical_files = sorted(DATA.glob("physical_*.csv"))

    if len(healthy_files) < 2 or not changed_files:
        raise RuntimeError(
            "Run signal_generator.py first to create virtual datasets."
        )

    # Build the baseline using valid healthy files only.
    healthy_features = []
    invalid_healthy_results = []

    for path in healthy_files:
        try:
            features = analyze_file(path)[3]
            healthy_features.append(features)
        except Exception as exc:
            invalid_healthy_results.append({
                "file": path.name,
                "data_type": "VIRTUAL",
                "status": "INVALID_DATA",
                "error": str(exc)
            })

    if len(healthy_features) < 2:
        raise RuntimeError(
            "At least two valid healthy files are required for the baseline."
        )

    baseline = build_healthy_baseline(healthy_features)

    all_results = invalid_healthy_results
    files_to_analyze = [
        (p, "VIRTUAL") for p in healthy_files + changed_files
    ]
    files_to_analyze += [(p, "PHYSICAL") for p in physical_files]

    for path, data_type in files_to_analyze:

        # Avoid analyzing healthy files twice.
        if any(r["file"] == path.name for r in invalid_healthy_results):
            continue

        try:
            time, signal, fs, features = analyze_file(path)
            comparisons, flagged = compare_with_baseline(features, baseline)
            status = determine_status(flagged)

            f_fft, a_fft = calculate_fft(signal, fs)
            f_psd, p_psd = calculate_psd(signal, fs)

            fig, ax = plt.subplots()
            ax.plot(f_fft, a_fft)
            ax.set_xlim(0, 40)
            ax.set_xlabel("Frequency (Hz)")
            ax.set_ylabel("Amplitude")
            ax.set_title(f"FFT - {path.stem}")
            fig.tight_layout()
            fig.savefig(RESULTS / f"{path.stem}_fft.png")
            plt.close(fig)

            fig, ax = plt.subplots()
            ax.semilogy(f_psd, p_psd)
            ax.set_xlim(0, 40)
            ax.set_xlabel("Frequency (Hz)")
            ax.set_ylabel("PSD (unit²/Hz)")
            ax.set_title(f"PSD - {path.stem}")
            fig.tight_layout()
            fig.savefig(RESULTS / f"{path.stem}_psd.png")
            plt.close(fig)

            all_results.append({
                "file": path.name,
                "data_type": data_type,
                "status": status,
                "sampling_rate_hz": fs,
                "flagged_features": flagged,
                "features": features,
                "baseline_comparison": comparisons
            })

        except Exception as exc:
            all_results.append({
                "file": path.name,
                "data_type": data_type,
                "status": "INVALID_DATA",
                "error": str(exc)
            })

    output = {
        "note": (
            "Illustrative virtual-data experiment only. "
            "Not evidence of real-bridge performance."
        ),
        "baseline": baseline,
        "results": all_results
    }

    with open(RESULTS / "analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Analysis complete. Results saved in: {RESULTS}")
if __name__ == "__main__":
    main()