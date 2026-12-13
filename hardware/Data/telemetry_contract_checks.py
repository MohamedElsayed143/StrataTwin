import math


MQTT_TOPIC = "strata-twin/bridge/sensors/telemetry"
MQTT_BUFFER_SIZE = 16_384
MQTT_PACKET_OVERHEAD_MARGIN = 64
EXPECTED_FIELDS = {
    "device_id",
    "sensor",
    "source",
    "boot_id",
    "session_id",
    "sequence",
    "timestamp",
    "clock_model",
    "sampling_rate_hz",
    "effective_sampling_rate_hz",
    "batch_publish_interval_ms",
    "missed_samples",
    "dropped_samples",
    "units",
    "axis_orientation",
    "bridge_state",
    "readings",
    "sample_timestamps_us",
}

VIRTUAL_BRIDGE_STATES = {
    "HEALTHY",
    "NORMAL_LOAD",
    "WARNING_STRESS",
    "CRITICAL_ANOMALY",
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_payload(payload):
    _require(isinstance(payload, dict), "payload must be an object")
    _require(set(payload) == EXPECTED_FIELDS, "payload fields do not match contract")

    source = payload["source"]
    _require(isinstance(source, str), "source must be a string")
    _require(source in {"simulation", "physical"}, "invalid source")

    expected_identity = {
        "simulation": ("ESP32_VIRTUAL_01", "ADXL345_Mock", "simulation_units"),
        "physical": ("ESP32_PHYSICAL_01", "ADXL345", "g"),
    }
    device_id, sensor, units = expected_identity[source]
    _require(payload["device_id"] == device_id, "device_id does not match source")
    _require(payload["sensor"] == sensor, "sensor does not match source")
    _require(payload["units"] == units, "units do not match source")
    _require(
        isinstance(payload["axis_orientation"], str)
        and bool(payload["axis_orientation"]),
        "axis_orientation must be a non-empty string",
    )
    if source == "physical":
        _require(
            payload["axis_orientation"] == "unknown",
            "physical orientation must remain unknown until surveyed",
        )
        _require(
            payload["bridge_state"] == "UNCLASSIFIED",
            "physical data must not claim a bridge condition",
        )
    else:
        _require(
            payload["axis_orientation"] == "virtual_model_xyz",
            "simulation orientation must identify model axes",
        )
        _require(
            payload["bridge_state"] in VIRTUAL_BRIDGE_STATES,
            "invalid simulation bridge_state",
        )

    for field in ("boot_id", "session_id"):
        _require(
            isinstance(payload[field], str) and bool(payload[field]),
            f"{field} must be a non-empty string",
        )
    _require(
        payload["session_id"] == f'{payload["boot_id"]}-session-1',
        "session_id must be derived from boot_id",
    )

    for field, minimum, maximum in (
        ("sequence", 1, 0xFFFFFFFF),
        ("timestamp", 0, 0xFFFFFFFF),
        ("batch_publish_interval_ms", 1, 0xFFFFFFFF),
        ("missed_samples", 0, 0xFFFFFFFF),
        ("dropped_samples", 0, 0xFFFFFFFF),
    ):
        value = payload[field]
        _require(
            isinstance(value, int) and not isinstance(value, bool),
            f"{field} must be an integer",
        )
        _require(minimum <= value <= maximum, f"{field} is out of range")

    _require(
        payload["clock_model"] == "esp32_boot_relative",
        "unsupported clock_model",
    )
    _require(
        payload["sampling_rate_hz"] == 50,
        "sampling_rate_hz must represent the configured 50 Hz target",
    )
    _require(
        isinstance(payload["sampling_rate_hz"], int)
        and not isinstance(payload["sampling_rate_hz"], bool),
        "sampling_rate_hz must be an integer",
    )
    _require(
        payload["batch_publish_interval_ms"] == 2000,
        "batch_publish_interval_ms must represent the configured 2000 ms gate",
    )

    readings = payload["readings"]
    timestamps = payload["sample_timestamps_us"]
    _require(isinstance(readings, list) and len(readings) == 100,
             "readings must contain exactly 100 samples")
    _require(
        isinstance(timestamps, list) and len(timestamps) == len(readings),
        "sample_timestamps_us must align one-to-one with readings",
    )
    _require(
        all(
            isinstance(timestamp, int) and not isinstance(timestamp, bool)
            and 0 <= timestamp <= 0x7FFFFFFFFFFFFFFF
            for timestamp in timestamps
        ),
        "sample timestamps must be non-negative signed 64-bit microseconds",
    )
    _require(
        all(later > earlier for earlier, later in zip(timestamps, timestamps[1:])),
        "sample timestamps must be strictly increasing",
    )
    _require(
        isinstance(payload["effective_sampling_rate_hz"], (int, float))
        and not isinstance(payload["effective_sampling_rate_hz"], bool)
        and math.isfinite(payload["effective_sampling_rate_hz"])
        and payload["effective_sampling_rate_hz"] > 0,
        "effective_sampling_rate_hz must be finite and positive",
    )

    measured_rate = (
        (len(timestamps) - 1) * 1_000_000
        / (timestamps[-1] - timestamps[0])
    )
    _require(
        math.isclose(
            payload["effective_sampling_rate_hz"],
            measured_rate,
            rel_tol=1e-5,
        ),
        "effective_sampling_rate_hz does not match timestamps",
    )

    for index, reading in enumerate(readings):
        _require(
            isinstance(reading, dict) and set(reading) == {"x", "y", "z"},
            f"reading {index} must contain exactly x, y, and z",
        )
        for axis in ("x", "y", "z"):
            value = reading[axis]
            _require(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value),
                f"reading {index}.{axis} must be finite numeric data",
            )

    return True


def compact_payload_size(payload):
    import json

    return len(json.dumps(payload, separators=(",", ":")).encode("utf-8"))


def estimated_mqtt_packet_size(payload):
    return (
        compact_payload_size(payload)
        + len(MQTT_TOPIC.encode("utf-8"))
        + MQTT_PACKET_OVERHEAD_MARGIN
    )
