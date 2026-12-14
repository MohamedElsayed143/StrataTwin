# Phase 1A — Model Description

## Purpose

The simulation provides a controllable, repeatable source of bridge vibration
data for the signal-processing and backend workstreams while the physical
prototype is being built. It is a **reduced-order mathematical model**, not a
finite-element representation of the real truss.

## Structural idealisation

The bridge is modelled as a simply supported **Euler–Bernoulli beam** along the
span. The beam is divided into `n_bays` equal elements, giving `n_bays + 1`
nodes. Each node has two degrees of freedom:

- vertical displacement,
- rotation.

The vertical displacements at the two end nodes are fixed to represent simple
supports. That leaves `2 · n_bays` free DOFs.

Each element uses the standard 4×4 Euler–Bernoulli stiffness and consistent mass
matrices:

```
K_e = EI / L³ · [[ 12,   6L,  -12,   6L],
                 [  6L,  4L²,  -6L,  2L²],
                 [-12,  -6L,   12,  -6L],
                 [  6L,  2L²,  -6L,  4L²]]

M_e = ρAL / 420 · [[ 156,  22L,   54, -13L],
                   [  22L,  4L²,  13L, -3L²],
                   [   54,  13L,  156, -22L],
                   [ -13L, -3L², -22L,  4L²]]
```

`EI` is calibrated so the healthy first natural frequency equals
`model.target_first_frequency_hz` (default 10 Hz). This keeps the model stable
when the span, mass, or bay count changes.

## Modal analysis

Assembling all elements gives the global mass matrix `M` and stiffness matrix
`K`. The generalised eigenproblem

```
K φ = ω² M φ
```

is solved with `scipy.linalg.eigh`. Eigenvalues are sorted, converted to
frequencies `f = ω / 2π`, and the requested number of mass-normalised mode
shapes is retained.

## Changed-stiffness scenario

Damage reduces the bending stiffness of selected elements:

```
EI_damaged = EI_healthy · (1 − stiffness_reduction)
```

The frequency shift therefore follows the expected trend: less stiffness means
lower natural frequencies. Localising the reduction near mid-span produces the
largest shift for the first bending mode.

## Explicit damage types

In addition to the generic ``changed_stiffness`` scenario, Phase 1A models three
explicit damage types as **local bending-stiffness proxies**:

| Damage type | Default bays | Stiffness reduction | Intended proxy |
|---|---:|---:|---|
| ``crack`` | ``[4]`` | 20 % | A single mid-span bay loses part of its bending stiffness. |
| ``loose_bolt`` | ``[3, 4]`` | 15 % | Two bays adjacent to the mid-span node lose part of their bending stiffness. |
| ``hole`` | ``[4]`` | 50 % | One mid-span bay loses a larger fraction of its bending stiffness. |

Each is applied exactly like ``changed_stiffness`` — the bending stiffness of the
listed elements is multiplied by ``(1 - stiffness_reduction)`` before the
eigenproblem is solved. The damage type selects which profile is used:

```
EI_damaged = EI_healthy · (1 − stiffness_reduction)
```

> These are **reduced-order stiffness proxies**, not validated physical crack,
> bolt-loss, or section-loss models. The simulation cannot distinguish a real
> crack from a loose bolt or a hole from a signal alone; it only demonstrates
> that different stiffness-loss patterns move the natural frequencies by
> different amounts. The ``condition`` column in exported data stays binary
> (``healthy`` / ``changed_stiffness``); the explicit damage type is carried in
> the ``damage_type`` column, trial metadata, manifest and backend session id.

The default damage type is ``changed_stiffness`` with bays ``[3, 4]`` and a
35 % reduction, which keeps existing datasets and figures stable.

## Traffic load cases

The structural condition and the traffic load case are independent dimensions.
Each load case changes three things:

| Load case | Added mass ratio | Target RMS | Excitation band |
|---|---:|---:|---|
| `no_traffic` | 0 % | 0.05 | 0.5–20 Hz |
| `normal_traffic` | 5 % | 0.50 | 0.5–30 Hz |
| `heavy_traffic` | 15 % | 1.50 | 0.5–30 Hz |

Added traffic mass is applied as `mass_scale = 1 + added_mass_ratio` on the deck
mass per unit length. It lowers every natural frequency by `1/√(1 + ratio)` and
is applied to both the healthy and changed model, so the damage-induced shift is
unchanged. Target RMS controls the amplitude of the generated signal and
therefore preserves the expected ordering:

```
no_traffic RMS  <  normal_traffic RMS  <  heavy_traffic RMS
```

This separation is intentional: heavy traffic can move a healthy bridge's
frequency down towards the no-traffic changed value. A detector must compare
against a healthy baseline for the same load case, not a single global baseline.

## Time-domain response

The response is computed by modal superposition. For each retained mode `i`:

```
q̈_i + 2 ζ ω_i q̇_i + ω_i² q_i = φ_iᵀ F(t)
ẍ_sensor(t) = Σ φ_i(sensor) · q̈_i(t)
```

Each mode is integrated as a state-space system with `scipy.signal.lsim`. The
output neglects the static feedthrough term (`D = 0`) so that the resonant,
low-mode response dominates, as it does in ambient vibration measurements.

The modal force is the projection of the excitation onto the mode shape:

```
p_i(t) = φ_iᵀ F(t)
```

By default the excitation is band-limited random force over the load case's
band (0.5–30 Hz for traffic, 0.5–20 Hz for ambient no-traffic). The force is
applied at mid-span. Alternatives are a Gaussian impulse and a harmonic force.

## Sensor model

- The acceleration is sampled at `acquisition.sensor_node` (default mid-span).
- The signal is scaled to the **load case's** target RMS, falling back to
  `acquisition.target_rms_acceleration` when the case does not define one. This
  preserves the no-traffic < normal < heavy amplitude ordering instead of
  flattening every case to one amplitude.
- Cross-axis leakage is applied with fixed ratios (`y` 0.15, `z` 0.10).
- Gaussian measurement noise with configured RMS is added to every axis.

## Reproducibility

Every trial uses a deterministic seed derived from
`dataset.seed + trial · 1000 + condition_offset + load_case_index · 50 000`. The
same configuration and seed therefore produce byte-identical signals.

## Key equations

| Quantity | Relation |
|---|---|
| Natural frequency | `f_i = √(λ_i) / 2π`, `λ_i` from `Kφ = λMφ` |
| Mass scaling | `f ∝ 1/√m` at fixed stiffness |
| Traffic mass | `m_traffic = m_deck · (1 + added_mass_ratio)` |
| Stiffness scaling | `f ∝ √k` at fixed mass |
| Damped oscillator | `q̈ + 2ζω q̇ + ω² q = p(t)` |
| Sensor output | `ẍ = Σ φ_i(s) q̈_i` |

## What this model is not

- It does not represent individual truss members, joints, or connections.
- It does not model torsion, lateral sway, or three-dimensional behaviour.
- It does not use measured material properties or experimental calibration.
- It does not model vehicle–bridge interaction; traffic is a scalar added mass
  plus a change in excitation amplitude and band.
- It is not validated against the physical prototype.
- Its frequencies and amplitudes are illustrative.

See [`assumptions-and-limitations.md`](assumptions-and-limitations.md).
