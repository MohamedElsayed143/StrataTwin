# Simulation Repository Hygiene Report

## Branch inspected

- Branch: `origin/Simulation-and-Bridge-Modeling`
- HEAD: `eae443fb71f659b95b0b9726d04d7bf708be5dd0`
- Merge base with `develop`: `98d2565610d17e764c703f7105109a9116229149`
- Divergence: 0 develop commits / 3 branch commits.

## Implementation

The branch adds a Python reduced-order simulation package:

- bridge geometry and mode solving
- response generation
- scenario/configuration handling
- sensitivity analysis
- visualization
- CSV, JSONL, and provenance export
- pytest configuration and tests

The README explicitly labels all outputs as synthetic, reduced-order data.
They are not physical measurements or validated finite-element damage evidence.

## Dataset and artifact inventory

The remote branch diff adds 118 tracked simulation files and 205,825 lines.
Artifact classes include:

- 41 CSV files
- 30 JSONL batch files
- 8 JSON configuration/metadata files
- 9 PNG figures
- 3 GIF animations

The data covers no, normal, and heavy traffic, healthy and changed-stiffness
trials, plus selected explicit damage and sensitivity scenarios.

## Source versus generated

### Track as source

- `simulation/stratatwin_sim/**/*.py`
- `simulation/tests/**/*`
- `simulation/configs/*.json`
- `simulation/README.md`
- `simulation/pytest.ini`
- `simulation/requirements*.txt`
- `simulation/docs/assumptions-and-limitations.md`
- `simulation/docs/phase-1a-model.md`
- `simulation/docs/sensitivity-analysis.md`

### Track as review fixtures or approved deliverables

- selected small sensitivity CSV
- approved provenance/metadata
- one clearly labeled canonical generated dataset for reproducibility
- reviewed PNG/GIF documentation figures

### Generate locally rather than duplicate

- repeated full trial CSV matrices
- repeated full JSONL batch matrices
- optional extra-crack/hole/loose-bolt directories
- regenerated plots and animations
- alternate load-case combinations

The branch can generate these artifacts from source/configuration and therefore
does not require uncontrolled duplication by every integration branch.

## Source/data separation

The README and generated provenance clearly describe synthetic source identity.
The simulation data should remain associated with `source=simulation` and must
never be presented as physical ADXL345 telemetry or a physical baseline.

The explicit damage types are stiffness proxies only. The frontend must not use
them to claim a validated crack location or hardware-confirmed damage.

## Recommended repository hygiene

1. Preserve source code, tests, configs, canonical provenance, and limitations.
2. Exclude accidental caches and virtual environments in `simulation/.gitignore`.
3. Remove no large files without branch-owner/leader approval.
4. Document the exact canonical data directory for reproducible tests.
5. Do not merge generated noise, plots, or alternate datasets without defining
   whether they are approved deliverables or reproducible outputs.
6. Keep simulation baselines source-matched to simulation, never physical.
