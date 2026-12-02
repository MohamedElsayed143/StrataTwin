# StrataTwin — Phase 1A Virtual Bridge Simulation

A configurable, reduced-order simulation of a simply supported truss bridge. It
produces a **healthy** vibration dataset and a **changed-stiffness** dataset
across three traffic load cases — **no traffic**, **normal traffic** and **heavy
traffic** — compatible with Pair 2's signal-processing pipeline and Pair 4's
backend batch contract.

Phase 1A extends the original load-case work with **explicit damage scenarios**:
`crack`, `loose_bolt` and `hole`, each represented as a local bending-stiffness
proxy on selected bridge bays. The existing `changed_stiffness` scenario (bays
`[3, 4]`, −35 %) is unchanged and remains the default, so all previously
generated PNGs/GIFs, datasets and Pair 2 globs stay valid.

> **This is synthetic data.** It comes from a reduced-order mathematical model.
> It is **not** a physical measurement and **not** a validated finite-element
> analysis. See [`simulation/docs/assumptions-and-limitations.md`](simulation/docs/assumptions-and-limitations.md).
> Damage types are stiffness proxies only — they cannot be distinguished from a
> real crack, loose bolt or hole from a signal alone.

---

## Bridge geometry

<div style="text-align: center">

![Truss side elevation — healthy vs changed-stiffness bridge with damaged deck elements highlighted.](simulation/docs/figures/bridge-geometry.png)

</div>

---

## Explicit damage geometry

<div style="text-align: center">

| `crack` (bay 4, −20 %) | `loose_bolt` (bays 3–4, −15 %) |
|---|---|
| ![Crack proxy — damaged deck elements in red.](simulation/docs/figures/crack/bridge-geometry.png) | ![Loose-bolt proxy — damaged deck elements in red.](simulation/docs/figures/loose_bolt/bridge-geometry.png) |

</div>

*Each explicit damage type highlights the bays where bending stiffness is reduced. These are reduced-order stiffness proxies, not validated physical crack or bolt models.*

---

## What it does

1. Idealises the bridge as an Euler–Bernoulli beam discretised into `n_bays`
   finite elements (vertical displacement + rotation per node, simple supports).
2. Calibrates the bending stiffness so the healthy first natural frequency
   matches a configured target (default 10 Hz).
3. Solves the generalised eigenproblem `Kφ = ω²Mφ` for natural frequencies and
   mode shapes.
4. Applies a controlled stiffness reduction to selected bays — either the
   generic `changed_stiffness` profile or one of the explicit damage proxies.
5. Repeats the response for three traffic load cases. Each case sets its own
   excitation band, target RMS and **added traffic mass**, so a heavy-traffic
   healthy bridge legitimately reads a lower frequency than a no-traffic healthy
   bridge.
6. Computes the time-domain acceleration by modal superposition under
   band-limited random excitation, adds measurement noise, and produces
   three-axis sensor records.
7. Exports Pair 2 CSV files, backend batch JSONL, and a provenance manifest.
8. Renders figures and a slow-motion animation of the bridge.

---

## Explicit damage scenarios

Phase 1A models three explicit damage types in addition to the generic
`changed_stiffness` scenario. Each is a **local bending-stiffness reduction**
applied to selected beam elements before the eigenproblem is solved:

| Damage type | Default bays | Stiffness reduction | Intended proxy |
|---|---:|---:|---|
| `changed_stiffness` (default) | `[3, 4]` | 35 % | Generic controlled stiffness reduction. |
| `crack` | `[4]` | 20 % | Single mid-span bay loses part of its bending stiffness. |
| `loose_bolt` | `[3, 4]` | 15 % | Two bays adjacent to the mid-span node lose part of their stiffness. |
| `hole` | `[4]` | 50 % | Single mid-span bay loses a larger fraction of its stiffness. |

The explicit types receive distinct deterministic seed offsets, so they produce
different signals from `changed_stiffness` even at similar reduction levels.
The exported CSV `condition` column stays binary (`healthy` /
`changed_stiffness`) for Pair 2 compatibility; the explicit damage type is
carried in a `damage_type` CSV column, in trial metadata, in the manifest, and
in the backend `session_id`.

> These are **reduced-order stiffness proxies**, not validated physical crack,
> bolt-loss, or section-loss models. The simulation cannot tell a real crack
> from a loose bolt or a hole from a signal alone — it only demonstrates that
> different stiffness-loss patterns move the natural frequencies by different
> amounts.

---

## Setup

```powershell
cd simulation
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## Commands

```powershell
# Natural frequencies of both conditions, per traffic load case
.\.venv\Scripts\python.exe -m stratatwin_sim model --config configs\default.json

# Same report for an explicit damage type (e.g. crack)
.\.venv\Scripts\python.exe -m stratatwin_sim model --config configs\default.json --damage-type crack

# Generate all condition × load-case combinations (default changed_stiffness)
.\.venv\Scripts\python.exe -m stratatwin_sim generate --config configs\default.json --out data\default

# Generate an explicit-damage dataset into its own directory
.\.venv\Scripts\python.exe -m stratatwin_sim generate --config configs\crack.json --out data\crack --damage-type crack

# Also write a flat Pair 2 folder for one selected load case
.\.venv\Scripts\python.exe -m stratatwin_sim generate --config configs\default.json --out data\default --pair2-dir data\default\pair2 --pair2-load-case normal_traffic

# Baseline check inside every traffic load case
.\.venv\Scripts\python.exe -m stratatwin_sim verify --config configs\default.json

# Parameter sensitivity sweep
.\.venv\Scripts\python.exe -m stratatwin_sim sweep --config configs\default.json

# Render geometry, mode shapes, response plots and animation (default damage type)
.\.venv\Scripts\python.exe -m stratatwin_sim visualize --config configs\default.json

# Render figures for an explicit damage type (writes to its own folder to preserve the defaults)
.\.venv\Scripts\python.exe -m stratatwin_sim visualize --config configs\crack.json --out-dir docs\figures\crack --damage-type crack
```

`generate` and `verify` accept `--load-cases no_traffic normal_traffic` to work
on a subset. `visualize` accepts `--load-case` to select which traffic case
drives the animation and `--damage-type` to select `changed_stiffness`, `crack`,
`loose_bolt` or `hole`. Figures are **not** regenerated into `simulation/docs/figures/`
unless you point `--out-dir` there, so the checked-in PNGs/GIF stay unchanged.

---

## Traffic load cases

| Load case | Added traffic mass | Target RMS | Purpose |
|---|---:|---:|---|
| `no_traffic` | 0 % | 0.05 | Ambient excitation only (wind, micro-tremor). |
| `normal_traffic` | 5 % | 0.50 | Light, intermittent vehicle traffic. |
| `heavy_traffic` | 15 % | 1.50 | Dense/heavy vehicles: larger excitation and added mass. |

Two effects are deliberately separated:

- **Amplitude** rises from no traffic to heavy traffic (target RMS).
- **Added mass** lowers the natural frequency of *both* the healthy and changed
  bridge. Heavy-traffic healthy (≈ 9.33 Hz) is therefore close to no-traffic
  changed (≈ 8.92 Hz). An absolute frequency threshold across load cases would
  confuse traffic with damage; the correct comparison is a healthy baseline
  **per load case**.

---

## Mode shapes

<div style="text-align: center">

![First four mode shapes — healthy solid vs changed dashed — with per-mode frequency shift and MAC table.](simulation/docs/figures/mode-shapes.png)

</div>

---

## Response comparison

<div style="text-align: center">

![Simulated waveform and amplitude spectrum per traffic load case — healthy vs changed stiffness.](simulation/docs/figures/response-comparison.png)

</div>

---

## Animation

<div style="text-align: center">

![Slow-motion first-mode comparison of healthy vs changed-stiffness bridge.](simulation/docs/figures/bridge-animation.gif)

</div>

`visualize` writes four files to `simulation/docs/figures/`:

| File | What it shows |
|---|---|
| `bridge-geometry.png` | Truss side elevation for the healthy bridge and the damaged bridge, with damaged deck elements highlighted. |
| `mode-shapes.png` | First four structural mode shapes (healthy solid, changed dashed), the frequency shift per mode, and a modal summary table with MAC values. |
| `response-comparison.png` | Three rows — one per traffic load case — each with the simulated waveform and amplitude spectrum for healthy vs changed. Dominant peaks are labelled. |
| `bridge-animation.gif` | Slow-motion animation of both bridges oscillating in their first mode for the selected load case (72 frames at 18 fps, ≈ 8× slow motion). |

Example output from the default configuration:

| Load case | Healthy f1 | Changed f1 | Shift | Pair 2 status |
|---|---:|---:|---:|---|
| No traffic | 10.00 Hz | 8.92 Hz | −10.78 % | NORMAL / POTENTIAL_ANOMALY |
| Normal traffic | 9.76 Hz | 8.71 Hz | −10.78 % | NORMAL / POTENTIAL_ANOMALY |
| Heavy traffic | 9.33 Hz | 8.32 Hz | −10.78 % | NORMAL / POTENTIAL_ANOMALY |

`verify` builds the healthy baseline separately inside each row, so all three
cases pass. The `changed_stiffness.json` preset (bays 2–5, −50 %) lowers the
no-traffic first frequency to **7.41 Hz** (−25.9 %).

---

## Outputs

```
data/default/
├── csv/
│   ├── no_traffic/
│   │   ├── healthy_trial_1.csv … healthy_trial_5.csv
│   │   └── changed_stiffness_trial_1.csv … changed_stiffness_trial_5.csv
│   ├── normal_traffic/
│   └── heavy_traffic/
├── batches/
│   └── {load_case}/{condition}_trial_{n}.jsonl
├── pair2/                       # optional flat export for one load case
│   ├── healthy_trial_1.csv …
│   └── changed_stiffness_trial_1.csv …
└── metadata.json                # config, load cases, damage types, seeds, frequencies, provenance
```

The CSV keeps Pair 2's required columns and appends the load case and damage
type:

```
timestamp, acceleration_x, acceleration_y, acceleration_z, condition, trial, load_case, damage_type
```

Pair 2's loader ignores the extra column, and the directory layout keeps its
`healthy_trial_*.csv` / `changed_stiffness_trial_*.csv` globs working unchanged.
Explicit damage types reuse the same `changed_stiffness` filenames and are
separated by output directory instead.

Batch JSONL records match the backend `VibrationBatchPayload` fields
(`device_id`, `sensor`, `session_id`, `sequence`, `timestamp`,
`sampling_rate_hz`, `bridge_state`, `source`, `readings`). The load case — and,
for explicit damage types, the damage type — is encoded in `session_id`
(for example `SIM-NORMAL-TRAFFIC-CHANGED-STIFFNESS-HOLE-T01`), because the
backend schema forbids extra fields. Default session ids stay byte-identical to
earlier datasets. The illustrative state mapping is:

| Condition | No traffic | Normal traffic | Heavy traffic |
|---|---|---|---|
| Healthy | `HEALTHY` | `NORMAL_LOAD` | `NORMAL_LOAD` |
| Changed stiffness | `WARNING_STRESS` | `WARNING_STRESS` | `CRITICAL_ANOMALY` |

---

## Configuration

Every parameter is configurable through JSON; presets are merged over the
built-in defaults. A preset can override one load case by name:

```json
{
  "load_cases": [
    {"name": "heavy_traffic", "target_rms_acceleration": 2.0}
  ]
}
```

| File | Purpose |
|---|---|
| `configs/default.json` | Baseline model, acquisition, load-case and damage settings. |
| `configs/changed_stiffness.json` | Stronger changed-stiffness preset (bays 2–5, −50 %). |
| `configs/crack.json` | Explicit crack proxy preset (bay 4, −20 %). |
| `configs/loose_bolt.json` | Explicit loose-bolt proxy preset (bays 3–4, −15 %). |
| `configs/hole.json` | Explicit hole / section-loss proxy preset (bay 4, −50 %). |
| `configs/added_noise.json` | Higher measurement noise. |
| `configs/impulse_excitation.json` | Impulse instead of random excitation. |

---

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The suite covers configuration and load-case validation, damage-profile
validation, modal properties, `f ~ 1/√m` scaling, seeded repeatability, Pair 2
CSV compatibility, backend batch validation, per-load-case distinguishability,
amplitude ordering across traffic cases, the traffic-mass frequency confound,
and explicit-damage distinguishability (`crack`, `loose_bolt`, `hole` each
shift the spectrum differently from healthy and from one another).

---

## Limitations

- All outputs are synthetic, reduced-order simulation data — not physical
  measurements and not a validated finite-element analysis.
- Frequencies are calibrated to a target, not measured from a prototype.
- Explicit damage types are local bending-stiffness proxies. They cannot
  distinguish a real crack from a loose bolt or a hole, and are not calibrated
  to physical damage.
- One damage type per dataset; generate separate directories for several types.

See [`simulation/docs/assumptions-and-limitations.md`](simulation/docs/assumptions-and-limitations.md)
for the full list.

---

Authored by [3bdelrahmanashraf](https://github.com/3bdelrahmanashraf)
