# StrataTwin Hardware — Phase A–F Results

**Branch:** `Hardware-&-Embedded-Systems`

**Audited base commit:** `9f79b7efe3466df2de0b436304b5a0221030ef62`

**Current readiness:** **NOT READY**

## Executive summary

The Hardware work now includes deterministic virtual signal generation,
non-blocking retry scheduling, an explicit MQTT packet buffer, API-result
logging, per-boot identity, sample timestamps, and an opt-in physical ADXL345
SPI path. Hardware-side Python checks pass. No firmware compiler, Wokwi
execution, physical measurement, active-publisher MQTT capture, Backend source,
or callable Signal Processing integration is available in this worktree.
Consequently, no full end-to-end or physical readiness claim is justified.

## Phase results

| Phase | Result |
|---|---|
| **A — Audit and evidence correction** | Confirmed the source and available serial evidence did not support the prior claim of 32 batches/160 readings or four test conditions plus recovery. The supplied log showed 16 batches/80 readings across three conditions. A local JSON print, Wi-Fi connection, and MQTT connection are not proof of broker receipt. See the [Phase A audit](Docs/Hardware-&-Embedded-Systems-phase-1/phase_1_hardware_audit.md) and [evidence-corrected report](Docs/Hardware-&-Embedded-Systems-phase-1/phase-1a-virtual-hardware-report.md). |
| **B — MQTT reliability** | Added scheduled Wi-Fi/MQTT reconnect attempts, PubSubClient buffer allocation checks/retry, packet-size preflight, `publish()` result checks, and explicit QoS 0/API-success logs. An earlier independent subscriber connected but received zero messages while no firmware publisher was active. No active publisher capture, Wokwi run, or interruption test is evidence-backed. See the [Phase B report](Docs/Hardware-&-Embedded-Systems-phase-1/phase_1b_mqtt_reliability_report.md) and [MQTT guide](Docs/Hardware-&-Embedded-Systems-phase-1/MQTT_RELIABILITY.md). |
| **C — Telemetry contract** | Hardware now emits explicit `simulation`/`physical` identity, per-boot/session identity, sequence, uptime and per-sample timing, units/orientation, and accounting metadata. The complete Hardware-side contract is documented, but Backend and Signal Processing acceptance is unverified. See the [current contract](Docs/Hardware-&-Embedded-Systems-phase-1/TELEMETRY_CONTRACT.md); the [original proposal](Docs/Hardware-&-Embedded-Systems-phase-1/telemetry_contract_proposal.md) is historical. |
| **D — Virtual sampling** | The firmware schedules 100 deterministic samples per batch toward 50 Hz and records observed timestamps. Offline model checks generated 100 samples at constructed 20,000 µs intervals and found dominant X frequencies of 2.00, 2.50, 3.50, and 4.50 Hz. These are simulation parameters, not measured firmware timing or bridge behavior. See the [Phase D report](Docs/Hardware-&-Embedded-Systems-phase-1/phase_1d_virtual_sampling_report.md) and [virtual model guide](Docs/Hardware-&-Embedded-Systems-phase-1/VIRTUAL_SIGNAL_MODEL.md). |
| **E — Physical ADXL345** | Added an opt-in SPI path with identity/configuration checks, raw XYZ conversion, timestamps, and distinct physical metadata. Offsets are zero, physical orientation is unknown, and physical state is `UNCLASSIFIED`. No physical board or bridge measurements were available, so hardware validation remains unperformed. See the [Phase E report](Docs/Hardware-&-Embedded-Systems-phase-1/phase_1e_physical_sensor_report.md) and [physical guide](Docs/Hardware-&-Embedded-Systems-phase-1/PHYSICAL_ADXL345_GUIDE.md). |
| **F — Final readiness** | No complete virtual-to-MQTT-to-Backend-to-processing workflow or physical end-to-end scenario has passed. Final status remains **NOT READY**. See the [historical Phase F report](Docs/Hardware-&-Embedded-Systems-phase-1/HARDWARE_FINAL_READINESS_REPORT.md) and the [current remediation report](Docs/Hardware-&-Embedded-Systems-phase-1/HARDWARE_REMEDIATION_REPORT.md). |

## Current remediation checks

- `python Data\validate_virtual_sampling.py`: passed all four deterministic
  model checks. Compact JSON sizes: 8,803 / 8,747 / 8,672 / 8,639 bytes;
  estimated MQTT packet sizes: 8,903 / 8,847 / 8,772 / 8,739 bytes. X dominant
  frequencies: 2.00 / 2.50 / 3.50 / 4.50 Hz.
- `python Data\test_telemetry_contract.py`: **14 tests passed**, including the
  complete documented example, field/type checks, timing consistency, source
  separation, and worst-width timestamp packet estimate.
- Worst-width timestamp plus model payload estimate: **9,926 bytes**, leaving
  **6,458 bytes** in the configured 16,384-byte buffer. This is an offline
  estimate, not device heap or publish evidence.
- `git diff --check`: passed.
- `arduino-cli`, `wokwi-cli`, and `pio`: not installed. Firmware compilation,
  Wokwi execution, physical tests, subscriber verification, Backend tests,
  Signal Processing tests, and Wi-Fi/MQTT interruption tests were not run.

## Confirmed issues and unresolved compatibility

- PubSubClient is QoS 0. `publish() == true` is API success only, not broker
  acknowledgment. No active publisher/subscriber proof exists.
- The 5-second retry schedule avoids explicit delay loops, but PubSubClient's
  `connect()` and `publish()` calls are synchronous; bounded blocking behavior
  was not tested.
- The current Backend source is absent locally. Available review documents
  describe a batch contract but also flag unversioned/extra-field and
  state-vocabulary compatibility concerns. Acceptance of the current
  `boot_id`, timing, accounting, unit/orientation fields, physical ID, and
  `UNCLASSIFIED`/`CRITICAL_ANOMALY` values is unverified.
- Signal Processing source is absent locally. Its review describes an offline
  timestamped CSV pipeline, not a batch/MQTT adapter; unit, axis, gap,
  insufficient-data, and source-safe baseline integration remain open.
- Wokwi has no ADXL345 part. No calibration, axis survey, physical sampling,
  or physical bridge validation is evidenced.

## Files and delivery

The [remediation report](Docs/Hardware-&-Embedded-Systems-phase-1/HARDWARE_REMEDIATION_REPORT.md)
lists implementation changes, inspected resources, test evidence, unverified
claims, and exact worktree status. The working tree is uncommitted; no changes
were staged, committed, or merged. No Backend or Signal Processing source was
modified.

**Conclusion:** This summary records Phases A–F and the current remediation
state. Do not mark the Hardware integration ready until firmware compilation,
active broker receipt, consumer schema compatibility, processing integration,
and physical validation (if required) are demonstrated with reproducible
evidence.
