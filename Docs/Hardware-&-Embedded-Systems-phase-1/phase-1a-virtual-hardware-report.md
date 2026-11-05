**Project:** StrataTwin — Bridge Vibration Monitoring  
**Reporting date:** 5 November 2026  
**Phase 1A:** Virtual Hardware (Wokwi) — implemented; validation evidence partially complete  
**Phase 1B:** Physical Hardware Validation — pending

> This report analyzes the supplied Wokwi/serial telemetry log. `ADXL345_Mock` readings are simulated and must not be represented as physical bridge measurements.

## 1. Objective

Build and exercise the virtual ESP32 data-acquisition pipeline: generate three-axis acceleration readings, package them into telemetry batches, connect over Wi-Fi to MQTT, and provide structured data for the Backend and Signal Processing pairs.

## 2. Firmware and project references

- Firmware: [`firmware_virtual.ino`](https://github.com/MohamedElsayed143/StrataTwin/blob/Hardware-%26-Embedded-Systems/Firmware/firmware_virtual.ino)
- Logs: [`phase-1a-virtual-telemetry.log`](https://github.com/MohamedElsayed143/StrataTwin/blob/Hardware-%26-Embedded-Systems/Data/phase-1a-virtual-telemetry.log)
- Branch: [`Hardware-&-Embedded-Systems`](https://github.com/MohamedElsayed143/StrataTwin/tree/Hardware-%26-Embedded-Systems)
- Phase 0 research: [`Docs/hardware-research.md`](https://github.com/MohamedElsayed143/StrataTwin/blob/Hardware-%26-Embedded-Systems/Docs/Research-phase-0/hardware-research.md) 
- Wokwi project URL: [**Source**](https://wokwi.com/projects/479868644322407425)

The source link is provided as the project reference. The metrics below are calculated from the supplied telemetry log.

## 3. Virtual configuration and observed output

| Parameter | Observed value |
|---|---|
| Virtual board | ESP32 / Wokwi |
| Wi-Fi SSID | `Wokwi-GUEST` |
| Device ID | `ESP32_VIRTUAL_01` |
| Sensor ID | `ADXL345_Mock` |
| Session ID | `SESSION_2026_01` |
| Declared sampling rate | 50 Hz |
| Readings per batch | 5 |
| Telemetry batches | 32 |
| Total XYZ readings | 160 |
| Reported runtime | 01:15.750 |

The log contains Wi-Fi and MQTT client connection messages. Broker-side receipt should be confirmed with an MQTT subscriber capture.

## 4. Telemetry structure

The observed payload includes device, sensor, session, sequence, timestamp, sampling-rate, bridge-state, and readings fields.

```json
{
  "device_id": "ESP32_VIRTUAL_01",
  "sensor": "ADXL345_Mock",
  "session_id": "SESSION_2026_01",
  "sequence": 1,
  "timestamp": 6936,
  "sampling_rate_hz": 50,
  "bridge_state": "HEALTHY",
  "readings": [
    { "x": -0.07, "y": 0.03, "z": 0.96 },
    { "x": -0.02, "y": 0.00, "z": 0.99 },
    { "x": 0.08, "y": 0.06, "z": 0.97 },
    { "x": 0.09, "y": -0.09, "z": 0.95 },
    { "x": 0.07, "y": -0.08, "z": 1.03 }
  ]
}
```

Confirm the exact topic, units, and schema version against the approved Data Contract before declaring final integration compliance.

## 5. Dataset composition

| Condition | Sequences | Batches | Readings |
|---|---:|---:|---:|
| NORMAL (initial) | 1–7 | 7 | 35 |
| TRAFFIC | 8–14 | 7 | 35 |
| CRACK / STRESS | 15–22 | 8 | 40 |
| LOOSE BOLT | 23–28 | 6 | 30 |
| NORMAL (recovery) | 29–32 | 4 | 20 |
| **Total** | **1–32** | **32** | **160** |

Initial and recovery NORMAL samples are combined for condition-level statistics (55 readings).

## 6. Analysis methodology

Total acceleration magnitude:

$$ A = \sqrt{x^2+y^2+z^2} $$

Approximate dynamic acceleration, assuming the sensor is stationary and gravity is aligned with +Z at approximately 1 g:

$$ A_d = \sqrt{x^2+y^2+(z-1)^2} $$

Dynamic RMS:

$$ A_{d,\text{RMS}} = \sqrt{\frac{1}{N}\sum_{i=1}^N A_{d,i}^2} $$

This gravity-offset calculation is an approximation, not tilt compensation or calibrated vibration isolation.

## 7. Results

### 7.1 Four-condition comparison

| Condition | Readings | Mean magnitude (g) | Dynamic RMS (g) | Mean magnitude change vs NORMAL |
|---|---:|---:|---:|---:|
| NORMAL | 55 | 0.993 | 0.093 | Baseline |
| TRAFFIC | 35 | 1.072 | 0.354 | +8.0% |
| CRACK / STRESS | 40 | 1.400 | 0.744 | +41.0% |
| LOOSE BOLT | 30 | 1.522 | 1.275 | +53.3% |


### 1. NORMAL — HEALTHY
`Baseline`

- Very low X/Y fluctuations.
- Stable Z-axis around 1g.
- Lowest vibration intensity.
- Establishes the reference condition.

### 2. TRAFFIC — NORMAL_LOAD
`Normal loading`
* Increased vibration from vehicle movement.
* Greater X/Y acceleration.
* Approximately 3.79× normal dynamic RMS.
* No structural damage necessarily implied.

### 3. CRACK/STRESS — WARNING_STRESS
`Structural warning`
* Significantly larger acceleration fluctuations.
* Increased Z-axis variation.
* Approximately 7.96× normal dynamic RMS.
* Indicates the simulated stress condition.

### 4. LOOSE BOLT — CRITICAL_ANOMALY
`Critical anomaly`
* Strong irregular X/Y fluctuations.
* Large acceleration spikes.
* Approximately 13.64× normal dynamic RMS.

### 7.2 Dynamic acceleration RMS

![Dynamic acceleration RMS](https://i.postimg.cc/d3VF3dDh/image.png)

The mock data shows increasing dynamic RMS across the programmed TRAFFIC, CRACK/STRESS, and LOOSE BOLT states. This confirms that the simulator produces distinguishable patterns; it does not validate real-world fault diagnosis.

### 7.3 Axis-wise variability

| Condition | σX (g) | σY (g) | σZ (g) |
|---|---:|---:|---:|
| NORMAL | 0.068 | 0.054 | 0.028 |
| TRAFFIC | 0.217 | 0.239 | 0.142 |
| CRACK / STRESS | 0.492 | 0.406 | 0.295 |
| LOOSE BOLT | 0.776 | 0.787 | 0.565 |

![Axis variability](assets/axis_variability.png)

### 7.4 Telemetry sequence timeline

![Sequence timeline](assets/sequence_timeline.png)

The timeline shows the programmed transition from NORMAL to TRAFFIC, CRACK/STRESS, LOOSE BOLT, and back to NORMAL. The recovery is a simulated state change, not proof of physical repair.

## 8. Phase 1A acceptance criteria

| Criterion | Status | Evidence / remaining action |
|---|---|---|
| ESP32 Wokwi simulation | Demonstrated in supplied run | Attach Wokwi project URL and screenshot |
| XYZ virtual readings generated | Demonstrated | 160 readings across 32 batches |
| Wi-Fi connection | Demonstrated in log | `Wokwi-GUEST` connection message |
| MQTT client connection | Demonstrated in log | Client reports connected; subscriber proof still needed |
| Approved Data Contract compliance | Partially verified | Confirm schema/version, topic, units with project lead and Pair 4 |
| Broker-side message reception | Pending evidence | Attach subscriber output |
| Connection-loss and retry/recovery | Not evidenced | Run deliberate disconnect/reconnect test |
| Dataset shared with Backend and Signal Processing | Pending confirmation | Share raw log and schema; record integration feedback |

### Phase 1A conclusion

The supplied run demonstrates virtual XYZ data generation, batching, Wi-Fi association, MQTT client connection, and structured telemetry output. It contains 32 batches and 160 readings across four simulated conditions plus a return to NORMAL.

The core virtual acquisition and telemetry-generation path has been demonstrated. Full acceptance should remain conditional on confirming the approved Data Contract, subscriber-side message receipt, and connection-loss/recovery behavior.

## 9. Phase 1B — Physical Hardware Validation (Pending)

- Wire ESP32-WROOM-32 and ADXL345 using SPI.
- Record pin mapping, sensor orientation, and mounting position.
- Securely mount the sensor at bridge mid-span with Pair 3 coordination.
- Configure and measure the real sampling interval.
- Capture physical X/Y/Z readings and check missing, irregular, repeated, saturated, or invalid samples.
- Run repeatable, documented vibration tests.
- Compare healthy readings with a controlled stiffness change only if safe and approved.
- Publish physical batches through the agreed MQTT topic.
- Share real datasets with Backend and Signal Processing.

## 10. Deliverables

| Deliverable | Status |
|---|---|
| Wokwi simulation project | Implemented; add project URL/evidence |
| ESP32 firmware source | Linked above |
| MQTT telemetry publisher | Client connection/output demonstrated; subscriber verification pending |
| Sample virtual telemetry batches | Captured: 32 batches / 160 readings |
| Physical sensor acquisition | Pending Phase 1B |
| Real vibration datasets | Pending Phase 1B |
| Hardware setup documentation | Pending Phase 1B |

## 11. Recommended repository structure

```text
Hardware-&-Embedded-Systems/
├── Docs/
│   ├── hardware-research.md
│   └── phase-1a-virtual-hardware-report.md
├── Firmware/
│   └── firmware_simualtor.ino
├── Data/
│   └── phase-1a-virtual-telemetry.log
└── Evidence/
    ├── wokwi-simulation.png
    ├── mqtt-subscriber-output.txt
    └── connection-recovery-test.txt
```

Keep the `assets/` folder next to the Markdown report so relative image links render on GitHub.

## 12. Limitations and next steps

1. `ADXL345_Mock` denotes simulated data, not physical sensor measurements.
2. A declared 50 Hz sampling rate is metadata; verify actual acquisition timing independently.
3. Five readings per batch and batch timestamps do not by themselves prove a 50 samples/second acquisition rate.
4. Total acceleration magnitude includes gravity.
5. The dynamic metric assumes a fixed sensor orientation and nominal +1 g Z gravity.
6. Amplitude metrics alone cannot reliably distinguish physical cracks from loose bolts; physical validation and frequency-domain analysis (FFT) are needed.
7. The supplied log does not establish broker-side receipt or reconnect/retry behavior.

## Appendix — Reproducibility

- Input: supplied serial telemetry log.
- Batches analyzed: 32.
- Readings analyzed: 160.
- Condition grouping: NORMAL sequences 1–7 and 29–32 combined; TRAFFIC 8–14; CRACK/STRESS 15–22; LOOSE BOLT 23–28.
- All acceleration values are reported in g, matching the supplied payload convention.
