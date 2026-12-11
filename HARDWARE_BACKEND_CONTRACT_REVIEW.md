# Hardware/Backend Contract Review

## Branches reviewed

- Backend: `feature/backend-data-architecture`
- Hardware: `Hardware-&-Embedded-Systems`

## MQTT and payload

- MQTT topic: `strata-twin/bridge/sensors/telemetry`
- Broker configuration is HiveMQ public MQTT at port 1883 in the reviewed
  firmware.
- The Hardware payload uses batch-oriented XYZ readings.
- The canonical sensor identities are:
  - `ADXL345` for the physical ADXL345 path
  - `ADXL345_Mock` for the virtual path
- Source values are `physical` and `simulation`.

## Backend current acceptance

The Backend Pydantic `VibrationBatchPayload` model sets
`ConfigDict(extra="forbid")`. It validates:

- `device_id`
- `sensor`/`sensor_id`
- `session_id`
- `sequence`/`sequence_number`
- `timestamp`/`device_timestamp_ms`
- `sampling_rate_hz`
- `bridge_state`
- optional `source`
- optional `sample_count`
- `readings`

Each XYZ reading also forbids extra fields.

## Hardware fields sent but not accepted by the current Backend schema

The firmware sends metadata beyond the current strict Backend fields, including:

- `boot_id`
- `clock_model`
- `batch_publish_interval_ms`
- `dropped_samples`
- `units`
- `axis_orientation`
- `sample_timestamps_us`
- `effective_sampling_rate_hz`

Some historical firmware/docs use `missed_samples` or `dropped_samples`
accounting; the exact adopted field must be selected explicitly rather than
aliased without a contract decision.

## Compatibility verdict

**NOT CURRENTLY COMPATIBLE AS A STRICT CONTRACT**

The extra-field policy in the Backend rejects Hardware metadata, even though that
metadata is useful and explicitly produced by the Hardware branch. This is not
resolved by making field names optional or by ignoring unknown fields.

## Smallest safe alignment

1. Branch owner approval is required for the canonical versioned payload DTO.
2. Add each approved metadata field to the Backend Pydantic model.
3. Preserve strict `extra="forbid"` behavior after the field list is complete.
4. Add type/range validation for timestamp arrays and timing fields.
5. Preserve `boot_id` and sequence/session identity for duplicate and reboot logic.
6. Preserve `units` and `axis_orientation`; never infer unknown values.
7. Separate `sampling_rate_hz` target configuration from
   `effective_sampling_rate_hz` measured/effective timing.
8. Keep physical `UNCLASSIFIED` bridge state distinct from normal/healthy.
9. Confirm the canonical missed-sample field name.
10. Add backend tests for every new field and for rejected unknown fields.

No validation weakening is recommended. No additional Hardware metadata should
be silently discarded.

## Physical and virtual semantics

The Hardware branch distinguishes:

- Physical: `ADXL345`, `source=physical`, `units=g`,
  `axis_orientation=unknown`, `UNCLASSIFIED` bridge state
- Virtual: `ADXL345_Mock`, `source=simulation`,
  `units=simulation_units`, `axis_orientation=virtual_model_xyz`

This separation is compatible with the project's source rules. The payload
must preserve it end-to-end.
