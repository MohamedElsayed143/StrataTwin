# Assumptions and Limitations

This document is required by Issue #10 ("Document all assumptions and limitations
of the model"). It applies to every dataset and figure produced by the
`simulation/` package.

## Data status

- All generated signals are **synthetic**.
- They are **not** measurements from the physical bridge.
- They are **not** output of a validated finite-element analysis.
- They must always be labelled `simulation` in downstream systems. The exported
  batch payloads set `source: "simulation"` and the manifest sets
  `data_type: "SIMULATION"`.

## Structural assumptions

1. **One-dimensional bending idealisation.** The bridge is represented by an
   Euler–Bernoulli beam along the span. The real structure is a three-dimensional
   truss with axial, bending, and joint behaviour.
2. **Linear elasticity.** Small displacements and linear material behaviour are
   assumed. Large deflections, buckling, yielding, and contact are not modelled.
3. **Simple supports.** Both ends are idealised as pinned supports with zero
   vertical displacement and free rotation. Real supports have finite stiffness
   and damping.
4. **Uniform properties.** Mass per unit length and element stiffness are uniform
   except where damage is explicitly applied.
5. **Damage model.** "Changed stiffness" and the explicit damage proxies
   (``crack``, ``loose_bolt``, ``hole``) are prescribed reductions of element
   bending stiffness. None of them is derived from or validated against a
   physical damage mechanism such as cracking, fatigue, bolt loosening, or a
   cut-out. They are reduced-order stiffness proxies only; the simulation cannot
   distinguish a real crack from a loose bolt or a hole from a signal alone.
6. **No member-level detail.** Individual truss members, gusset plates, and
   connection slip are not represented.
7. **No torsional or lateral modes.** Only vertical bending is included.
8. **No soil–structure interaction.** The supports are assumed rigid.

## Damping assumptions

- Damping is **modal** with a single constant ratio (default 2 %).
- This is a modelling convenience, not a measured property of the prototype.
- Frequency-dependent or amplitude-dependent damping is not represented.

## Excitation assumptions

- The excitation is band-limited random force over the load case's band
  (0.5–30 Hz for traffic, 0.5–20 Hz for ambient no-traffic).
- A point force is applied at a configured node; the real bridge is excited by
  ambient vibration, traffic, or a shaker through a mount.
- The impulse and harmonic options are idealised inputs.
- The response is normalised to a **per-load-case** target RMS, so the amplitude
  ordering (no traffic < normal < heavy) is preserved. Absolute amplitudes are
  not physically calibrated.

## Traffic assumptions

- Traffic is represented only as (a) added deck mass and (b) a change in
  excitation amplitude and band.
- Vehicle–bridge interaction, axle loads, road roughness, speed, spacing and
  suspension dynamics are not modelled.
- The added-mass ratios (0 %, 5 %, 15 %) and target RMS values (0.05, 0.50, 1.50)
  are illustrative, not measured.
- The same load case is applied to the healthy and changed models, so the
  damage-induced frequency ratio is unchanged.
- Absolute frequency must not be compared across load cases: heavy traffic lowers
  a healthy bridge's frequency and can resemble no-traffic damage.

## Sensor assumptions

- The accelerometer is idealised as a point measurement of vertical
  acceleration at one node.
- Cross-axis leakage is a fixed ratio, not a sensor-specific calibration.
- Noise is additive Gaussian with a configured RMS.
- Sensor dynamics, clipping, drift, and temperature effects are not modelled.

## Analysis assumptions

- Feature extraction mirrors Pair 2's pipeline (Hann-windowed FFT, Welch PSD,
  5–20 Hz band power). It is a compatibility check, not an independent
  validation.
- The Pair 2 status model uses a 3σ healthy baseline. That baseline is built
  **separately for each traffic load case**; a global baseline would confuse
  traffic-induced frequency shifts with damage. The rule itself is owned by
  Pair 2 and may change.
- The backend `bridge_state` labels used in the batch export are an illustrative
  presentation mapping, not a validated decision rule.

## Known limitations

- **Frequencies are illustrative.** They are calibrated to a target, not measured
  from the prototype.
- **Mode order and spacing are beam-like.** A real truss may have different mode
  ordering, closely spaced modes, and torsional components.
- **Damage localisation is limited.** A stiffness reduction is prescribed at known
  elements; the simulation does not demonstrate damage detection or
  localisation algorithms.
- **Explicit damage types are proxies only.** ``crack``, ``loose_bolt`` and
  ``hole`` are local bending-stiffness reductions, not physical damage models.
  They cannot be distinguished from one another on the basis of the simulated
  signal alone, and their frequency shifts are not calibrated to real damage.
- **One damage type per dataset.** A generated dataset covers exactly one damage
  type; several types require separate output directories.
- **No environmental variability.** Temperature, humidity, support settlement,
  and boundary-condition changes are absent.
- **Traffic is not a vehicle model.** Load cases are scalar changes to mass,
  amplitude and band, not moving axle loads.
- **Load-case values are illustrative.** The 0/5/15 % added mass and 0.05/0.50/
  1.50 RMS targets are chosen to create a clear, testable separation, not to
  match a real bridge.
- **No model updating.** The model is not calibrated against experimental modal
  data.
- **Single sensor location.** Spatial resolution is limited to the configured
  node.

## Intended use

- Generating repeatable datasets for pipeline development.
- Testing signal-processing and backend integration before hardware is ready.
- Demonstrating the expected direction of frequency shifts under stiffness loss.
- Producing explanatory figures for reports and presentations.

## Not intended for

- Certifying structural safety.
- Claiming damage detection performance on the real bridge.
- Replacing experimental modal analysis.
- Publishing frequency values as physical properties of the prototype.

## Validation path

When the physical prototype is available, the model should be updated using
measured geometry, material properties, boundary conditions, and experimental
modal data. Until then, all outputs remain synthetic and illustrative.
