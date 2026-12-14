# Final StrataTwin Telemetry Contract

## Transport

MQTT physical telemetry uses topic
`strata-twin/bridge/sensors/telemetry`. Management and query operations use
FastAPI REST endpoints. The JSON batch is accepted by
`POST /api/batches` with strict Pydantic `extra="forbid"` validation.

## Canonical batch fields

| Field | Type | Required | Storage | Meaning |
|---|---|---:|---|---|
| `device_id` | nonblank string <=128 | yes | VibrationBatch/Device | Publisher identity |
| `sensor` or `sensor_id` | nonblank string <=128 | yes | VibrationBatch/Sensor | `ADXL345` or `ADXL345_Mock` |
| `session_id` | nonblank string <=128 | yes | VibrationBatch/TestSession | Session identity |
| `sequence` or `sequence_number` | strict integer 1..4294967295 | yes | Stored | Batch sequence |
| `timestamp` or `device_timestamp_ms` | strict integer 0..4294967295 | yes | Stored | Device/uptime timestamp in milliseconds |
| `sampling_rate_hz` | finite float 0<rate<=10000 | yes | Stored | Configured/advertised target; not measured rate |
| `effective_sampling_rate_hz` | finite float 0<rate<=10000 | optional | Stored | Effective/measured timing when supported |
| `bridge_state` | enum | yes | Stored | `HEALTHY`, `NORMAL_LOAD`, `WARNING_STRESS`, or `CRITICAL_ANOMALY` |
| `source` | `simulation` or `physical` | optional compatibility input | Stored/resolved | Explicit source; known virtual device may imply simulation |
| `boot_id` | nonblank string <=128 | optional | Stored | ESP32 boot identity |
| `clock_model` | nonblank string <=128 | optional | Stored | Timing model, for example `esp32_boot_relative` |
| `batch_publish_interval_ms` | integer 0..4294967295 | optional | Stored | Publish interval target |
| `dropped_samples` | integer 0..4294967295 | optional | Stored | Canonical dropped/missed sample count |
| `units` | nonblank string <=64 | optional | Stored | Authoritative telemetry unit |
| `axis_orientation` | nonblank string <=128 | optional | Stored | Physical or virtual axis definition |
| `sample_timestamps_us` | ordered integer array | optional | Stored | Per-reading timestamp values in microseconds |
| `sample_count` | strict integer 1..4096 | optional | Validated | Must equal `readings` length |
| `readings` | array of XYZ objects | yes | Stored | Ordered finite numeric acceleration samples |

No `missed_samples` alias is accepted. `dropped_samples` is the canonical
accounting field.

## Validation rules

- XYZ values must be finite numbers and not booleans.
- `sample_timestamps_us.length` must equal `readings.length`.
- Timestamp values must be non-negative and nondecreasing.
- `sample_count`, when present, must equal `readings.length`.
- Unknown fields are rejected.
- Unknown or missing `source` is not converted to a physical source.
- Physical orientation remains unknown unless explicitly validated.
- A 5-reading batch is insufficient for the current frequency pipeline.
- Uniform sampling requires timestamps and an effective measured rate before
  the callable processor treats the window as frequency-ready.

## Physical example

```json
{
  "device_id": "ESP32_PHYSICAL_01",
  "sensor": "ADXL345",
  "session_id": "PHYSICAL_SESSION_001",
  "sequence": 12,
  "timestamp": 45000,
  "sampling_rate_hz": 50,
  "effective_sampling_rate_hz": 49.8,
  "bridge_state": "UNCLASSIFIED",
  "source": "physical",
  "boot_id": "esp32-boot-001",
  "clock_model": "esp32_boot_relative",
  "batch_publish_interval_ms": 2000,
  "dropped_samples": 0,
  "units": "g",
  "axis_orientation": "unknown",
  "sample_count": 100,
  "sample_timestamps_us": [100000, 120020, 140040],
  "readings": [
    {"x": 0.01, "y": -0.02, "z": 1.02},
    {"x": 0.02, "y": -0.01, "z": 1.01}
  ]
}
```

The example is abbreviated; real `sample_timestamps_us` and `readings` lengths
must match and the full array may contain up to 4096 samples.

## Simulation example

```json
{
  "device_id": "ESP32_VIRTUAL_01",
  "sensor": "ADXL345_Mock",
  "session_id": "SIM_NORMAL_TRAFFIC_001",
  "sequence": 1,
  "timestamp": 1000,
  "sampling_rate_hz": 50,
  "effective_sampling_rate_hz": 50,
  "bridge_state": "HEALTHY",
  "source": "simulation",
  "boot_id": "virtual-boot-001",
  "clock_model": "esp32_boot_relative",
  "batch_publish_interval_ms": 2000,
  "dropped_samples": 0,
  "units": "simulation_units",
  "axis_orientation": "virtual_model_xyz",
  "sample_count": 2,
  "sample_timestamps_us": [0, 20000],
  "readings": [
    {"x": 0.1, "y": 0.0, "z": 0.5},
    {"x": 0.12, "y": 0.01, "z": 0.49}
  ]
}
```

The example is synthetic and not a physical measurement.

## REST representations

The vibration series response includes:

- `sensorId`
- `batchId`
- `sampleRateHz`
- `effectiveSamplingRateHz`
- `unit`
- `axis`
- `axisOrientation`
- `source`
- `bootId`
- `sampleTimestampsUs`
- `droppedSamples`
- `samples`
- `receivedAt`
- `deviceTimestampMs`
- `sequence`

Unknown units, axis orientation, effective rates, boot IDs, and timestamp arrays
remain `unknown` or `null`; they are not guessed.
