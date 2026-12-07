# StrataTwin — Phase 1A Virtual Hardware Report (Evidence-Corrected)

**Audit status:** Evidence reconciled against commit `9f79b7efe3466df2de0b436304b5a0221030ef62`

## Scope and limitation

The firmware is a Wokwi virtual telemetry generator. `ADXL345_Mock` readings are generated with `random(...)`; they are not accelerometer measurements. No ADXL345 part is in `Data/diagram.json`, and the firmware has no ADXL345 driver or SPI sensor acquisition.

This report supersedes earlier 32-batch, 160-reading, loose-bolt, and broker-receipt claims. Those claims are unsupported by the supplied serial log and are not repeated here.

## Verified firmware configuration

- Virtual board: ESP32 DevKit C V4 in Wokwi
- Wi-Fi SSID: `Wokwi-GUEST`
- MQTT broker: `broker.hivemq.com:1883`
- Topic: `strata-twin/bridge/sensors/telemetry`
- Device ID: `ESP32_VIRTUAL_01`
- Sensor identifier: `ADXL345_Mock`
- Fixed session ID: `SESSION_2026_01`
- Hardcoded metadata: `sampling_rate_hz = 50`
- Readings per batch: 5 randomized XYZ objects
- Nominal publishing interval: 2 seconds
- State timer: nominally 15 seconds

## Supplied serial evidence

The supplied log contains:

- 16 `Seq` telemetry sections
- 16 JSON payload objects
- 80 XYZ readings
- 5 `HEALTHY` batches
- 7 `NORMAL_LOAD` batches
- 4 `WARNING_STRESS` batches
- One Wi-Fi timeout message
- MQTT client connection failures and successful `[CONNECTED]` messages

It does not contain:

- A `CRITICAL_ANOMALY`/loose-bolt batch
- A recovery batch
- 32 telemetry batches
- 160 XYZ readings
- A broker subscriber capture
- Proof of MQTT payload receipt

The log is Serial evidence only. Printing JSON or seeing `[CONNECTED]` is not independent broker-delivery evidence.

## Payload

The payload contains `device_id`, `sensor`, `session_id`, `sequence`, `timestamp`, `sampling_rate_hz`, `bridge_state`, and `readings`. It does not contain `source`. Compact payload estimates from the 16 log objects are 322–336 bytes.

The `timestamp` is `millis()` uptime in milliseconds. It is not UTC or Unix epoch time. There are no per-reading timestamps.

## Sampling conclusion

The 50 Hz value is metadata only. The code performs no sensor read, 20 ms timed delay, or timed five-sample acquisition. Five random readings are generated together and placed into a batch every nominal 2 seconds. Actual acquisition and effective sampling rate are therefore unverified.

## MQTT conclusion

The firmware attempts MQTT connection and reconnection. It does not set a PubSubClient packet buffer, does not check `publish()`'s return value, and does not explicitly reconnect Wi-Fi after setup-time loss.

Complete broker delivery remains unverified. The log does not establish MQTT packet delivery or stable recovery after an actual Wi-Fi interruption.

## Hardware readiness

`Data/diagram.json` contains only an ESP32 and `wokwi-internet`. There is no ADXL345 part, sensor driver, SPI initialization, sensor-reading implementation, calibration, units, or orientation metadata. Physical hardware validation is pending.

## Remaining decisions

The project leader must decide contract additions or changes, including `source`, timestamp semantics, session and sequence reset behavior, sampling and batch timing, MQTT acknowledgment/retry behavior, units, axis orientation, and whether 50 Hz will become an acquisition requirement.

No payload, firmware, Backend, or Signal Processing changes are made in this evidence-correction phase.
