import json
import math

from telemetry_contract_checks import (
    MQTT_BUFFER_SIZE,
    estimated_mqtt_packet_size,
    validate_payload,
)


RATE_HZ = 50
SAMPLE_INTERVAL_US = 20_000
READINGS_PER_BATCH = 100
PUBLISH_INTERVAL_MS = 2_000
BRIDGE_STATES = {
    "NORMAL": "HEALTHY",
    "TRAFFIC": "NORMAL_LOAD",
    "CRACK/STRESS": "WARNING_STRESS",
    "LOOSE_BOLT": "CRITICAL_ANOMALY",
}

STATES = {
    "NORMAL": (2.0, 0.04, None, 0.0, 0.008),
    "TRAFFIC": (2.5, 0.12, 6.0, 0.025, 0.018),
    "CRACK/STRESS": (3.5, 0.28, 8.0, 0.080, 0.035),
    "LOOSE_BOLT": (4.5, 0.45, 10.0, 0.160, 0.080),
}


def virtual_noise(seed):
    value = (seed * 1103515245 + 12345) & 0xFFFFFFFF
    value = (value >> 16) & 0x7FFF
    return value / 16383.5 - 1.0


def generate_sample(state, state_index, sample_index):
    base_frequency, primary_amplitude, secondary_frequency, secondary_amplitude, noise_level = STATES[state]
    time_seconds = sample_index / RATE_HZ
    primary = primary_amplitude * math.sin(2 * math.pi * base_frequency * time_seconds)
    secondary = 0.0
    if secondary_frequency is not None:
        secondary = secondary_amplitude * math.sin(
            2 * math.pi * secondary_frequency * time_seconds
        )

    seed = sample_index + state_index * 10000
    x = primary * 0.55 + secondary * 0.35 + noise_level * virtual_noise(seed)
    y = (
        primary * 0.35
        - secondary * 0.45
        + noise_level * virtual_noise(seed + 101)
    )
    z = (
        1.0
        + primary
        + secondary * 0.5
        + noise_level * virtual_noise(seed + 202)
    )
    return {"x": x, "y": y, "z": z}


def dominant_frequency(readings, axis):
    values = [reading[axis] for reading in readings]
    mean = sum(values) / len(values)
    centered = [value - mean for value in values]
    best_bin = 1
    best_power = -1.0

    for bin_number in range(1, len(centered) // 2 + 1):
        real = 0.0
        imag = 0.0
        for index, value in enumerate(centered):
            angle = -2.0 * math.pi * bin_number * index / len(centered)
            real += value * math.cos(angle)
            imag += value * math.sin(angle)
        power = real * real + imag * imag
        if power > best_power:
            best_power = power
            best_bin = bin_number

    return best_bin * RATE_HZ / len(centered)


def main():
    assert 1_000_000 // RATE_HZ == 20_000
    assert READINGS_PER_BATCH == 100
    assert PUBLISH_INTERVAL_MS == 2_000

    for state_index, state in enumerate(STATES):
        readings = [
            generate_sample(state, state_index, sample_index)
            for sample_index in range(READINGS_PER_BATCH)
        ]
        repeated_readings = [
            generate_sample(state, state_index, sample_index)
            for sample_index in range(READINGS_PER_BATCH)
        ]
        assert repeated_readings == readings
        payload = {
            "device_id": "ESP32_VIRTUAL_01",
            "sensor": "ADXL345_Mock",
            "source": "simulation",
            "boot_id": "model-boot-001",
            "session_id": "model-boot-001-session-1",
            "sequence": state_index + 1,
            "timestamp": 17053,
            "clock_model": "esp32_boot_relative",
            "sampling_rate_hz": RATE_HZ,
            "effective_sampling_rate_hz": (
                (READINGS_PER_BATCH - 1) * 1_000_000
                / (SAMPLE_INTERVAL_US * (READINGS_PER_BATCH - 1))
            ),
            "batch_publish_interval_ms": PUBLISH_INTERVAL_MS,
            "sample_timestamps_us": [
                1_000_000 + sample_index * SAMPLE_INTERVAL_US
                for sample_index in range(READINGS_PER_BATCH)
            ],
            "missed_samples": 0,
            "dropped_samples": 0,
            "units": "simulation_units",
            "axis_orientation": "virtual_model_xyz",
            "bridge_state": BRIDGE_STATES[state],
            "readings": readings,
        }

        assert len(readings) == READINGS_PER_BATCH
        assert len(payload["readings"]) == 100
        assert payload["sampling_rate_hz"] == 50
        assert payload["batch_publish_interval_ms"] == 2000
        assert len(payload["sample_timestamps_us"]) == READINGS_PER_BATCH
        assert all(
            later - earlier == SAMPLE_INTERVAL_US
            for earlier, later in zip(
                payload["sample_timestamps_us"],
                payload["sample_timestamps_us"][1:],
            )
        )
        assert payload["source"] == "simulation"
        assert payload["units"] == "simulation_units"
        assert payload["bridge_state"] == BRIDGE_STATES[state]
        assert validate_payload(payload)

        compact = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        estimated_packet_size = estimated_mqtt_packet_size(payload)
        assert estimated_packet_size <= MQTT_BUFFER_SIZE

        primary_frequency = STATES[state][0]
        detected = dominant_frequency(readings, "x")
        assert abs(detected - primary_frequency) < 1.0, (
            state,
            primary_frequency,
            detected,
        )
        print(
            f"{state}: readings={len(readings)}, "
            f"modeled_interval_us={SAMPLE_INTERVAL_US}, "
            f"payload_bytes={len(compact)}, "
            f"estimated_packet_bytes={estimated_packet_size}, "
            f"x_dominant_hz={detected:.2f}"
        )


if __name__ == "__main__":
    main()
