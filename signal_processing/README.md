# Phase 1B — Physical Data Validation (Starter Submission)

## What is included
- Virtual signal generation for healthy and changed-stiffness conditions.
- One preprocessing pipeline used for every CSV input.
- FFT and Welch PSD analysis.
- Feature extraction (dominant frequency, peak magnitude, RMS, band power, standard deviation).
- Healthy baseline using mean and sample standard deviation.
- Initial statistical/rule-based status: NORMAL / POTENTIAL_ANOMALY / INVALID_DATA.
- FFT/PSD plots and JSON analysis output.

## Run
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Install dependencies:
   `pip install -r requirements.txt`
4. Generate illustrative virtual data:
   `python signal_generator.py`
5. Run the pipeline:
   `python main.py`
6. Inspect `results/analysis_results.json` and the PNG plots in `results/`.

## Physical data input
The same pipeline accepts a physical CSV with:
- `timestamp` (seconds)
- `acceleration_x`
- `acceleration_y`
- `acceleration_z`

To analyze a physical file, copy it into `data/` and name it `physical_<trial-name>.csv`. Re-run `python main.py`; the same pipeline will process it and label it `PHYSICAL` in the JSON output. Confirm the sensor units, axis, sensor position/orientation, sampling rate, and test condition with Pair 1 before interpreting results.

## Important scientific limitations
- The included datasets are synthetic examples, not measurements from a physical bridge.
- The 10 Hz and 8.5 Hz components are illustrative assumptions, not values from Pair 3's validated simulation.
- The 5–20 Hz band is an initial example band and must be agreed with the team.
- The 3-sigma rule is an initial statistical rule, not a calibrated engineering threshold.
- A flagged feature means `POTENTIAL_ANOMALY`; it does not identify a defect or prove structural damage.
- FFT analysis assumes uniformly sampled data. This pipeline rejects noticeably irregular timestamps rather than silently treating them as uniform.
- No Machine Learning is used.

## Phase 1B status
Virtual pipeline: implemented and testable.
Physical dataset validation: pending receipt of Pair 1 data.
Virtual-vs-physical comparison: pending receipt of Pair 1 data and Pair 3 simulation parameters.
