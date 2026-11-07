# Phase 1B — Physical Data Validation
## Signal Processing Work Package

### 1. Objective
Implement a consistent signal-processing pipeline and validate it first on virtual vibration datasets. The same processing functions are intended to process physical accelerometer recordings when Pair 1 supplies them.

### 2. Implemented workflow
CSV ingestion and validation → DC-offset removal → FFT and Welch PSD → feature extraction → healthy statistical baseline → rule-based status.

### 3. Virtual experiment
The starter generator creates five healthy trials and five changed-stiffness trials. The generated signals use illustrative dominant components of 10.0 Hz and 8.5 Hz respectively, with added harmonic content and random noise. These values are demonstration assumptions only and must be replaced/confirmed using Pair 3 simulation parameters.

### 4. Extracted features
- Dominant frequency (Hz)
- Peak magnitude
- RMS
- PSD band power from 5–20 Hz (illustrative band)
- Signal standard deviation

### 5. Baseline and initial decision rule
The healthy baseline stores the mean and sample standard deviation of each feature across healthy trials. A feature is flagged when its absolute Z-score exceeds 3. Special handling is applied when the baseline standard deviation is zero or near zero, using direct deviation from the baseline mean rather than relying on an unstable Z-score. The overall status is `POTENTIAL_ANOMALY` if one or more features are flagged; otherwise it is `NORMAL`. Invalid or non-uniformly sampled data is rejected and reported as `INVALID_DATA`.

### 6. Validation findings to report
The initial virtual-data experiment processed ten trials successfully:

Five healthy trials were classified as NORMAL.

Five changed-stiffness trials were classified as POTENTIAL_ANOMALY.

Healthy trials maintained a dominant frequency of approximately 10.0 Hz.

Changed-stiffness trials showed dominant-frequency shifts between 8.4 and 8.6 Hz.

Peak magnitude decreased in the changed-stiffness trials.

PSD band power in the illustrative 5–20 Hz range increased.

RMS and signal standard deviation did not consistently exceed the anomaly threshold.

These results demonstrate that the initial rule-based pipeline distinguishes the two illustrative virtual conditions. They do not establish real-world structural damage detection performance.

Physical validation remains pending until accelerometer datasets are received from Pair 1.

### 7. Dependencies and pending work
- Pair 3: validated virtual simulation parameters and datasets.
- Pair 1: physical accelerometer CSVs, units, axis, sensor location/orientation, sampling settings, excitation method, and trial labels.
- Pair 4: agreement on input/output schema and status names.

### 8. Limitations
This is an initial statistical/rule-based validation pipeline, not a Machine Learning model. Frequency shifts and statistical flags are indicators for further investigation; they do not uniquely identify a structural defect or prove damage. Repeatability and detection limits require repeated controlled experiments.

### 9. Deliverables
Python modules, generated virtual CSV trials, FFT/PSD plots, JSON output, and this report.
