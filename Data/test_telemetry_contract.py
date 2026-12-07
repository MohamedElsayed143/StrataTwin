import copy
import json
import math
import unittest
from pathlib import Path

from telemetry_contract_checks import EXPECTED_FIELDS, validate_payload
from telemetry_contract_checks import estimated_mqtt_packet_size, MQTT_BUFFER_SIZE
from validate_virtual_sampling import generate_sample


ROOT = Path(__file__).resolve().parents[1]
FIRMWARE_PATH = ROOT / "Firmware" / "firmware_virtual.ino"
CONTRACT_PATH = (
    ROOT
    / "Docs"
    / "Hardware-&-Embedded-Systems-phase-1"
    / "TELEMETRY_CONTRACT.md"
)


def make_payload(source="simulation"):
    timestamps = [1_000_000 + index * 20_000 for index in range(100)]
    if source == "physical":
        device_id = "ESP32_PHYSICAL_01"
        sensor = "ADXL345"
        units = "g"
        orientation = "unknown"
        bridge_state = "UNCLASSIFIED"
    else:
        device_id = "ESP32_VIRTUAL_01"
        sensor = "ADXL345_Mock"
        units = "simulation_units"
        orientation = "virtual_model_xyz"
        bridge_state = "HEALTHY"

    return {
        "device_id": device_id,
        "sensor": sensor,
        "source": source,
        "boot_id": "test-boot-id",
        "session_id": "test-boot-id-session-1",
        "sequence": 1,
        "timestamp": 12_345,
        "clock_model": "esp32_boot_relative",
        "sampling_rate_hz": 50,
        "effective_sampling_rate_hz": 50.0,
        "batch_publish_interval_ms": 2000,
        "missed_samples": 0,
        "dropped_samples": 0,
        "units": units,
        "axis_orientation": orientation,
        "bridge_state": bridge_state,
        "sample_timestamps_us": timestamps,
        "readings": [{"x": 0.0, "y": 0.0, "z": 0.0} for _ in timestamps],
    }


class TelemetryContractTests(unittest.TestCase):
    def test_valid_virtual_and_physical_payloads(self):
        self.assertTrue(validate_payload(make_payload("simulation")))
        self.assertTrue(validate_payload(make_payload("physical")))

    def test_documented_json_example_is_a_complete_contract_payload(self):
        markdown = CONTRACT_PATH.read_text(encoding="utf-8")
        example = markdown.split("```json\n", 1)[1].split("\n```", 1)[0]
        payload = json.loads(example)
        self.assertTrue(validate_payload(payload))

    def test_each_virtual_state_uses_its_contract_state(self):
        expected = {
            "HEALTHY",
            "NORMAL_LOAD",
            "WARNING_STRESS",
            "CRITICAL_ANOMALY",
        }
        source = FIRMWARE_PATH.read_text(encoding="utf-8")
        for bridge_state in expected:
            with self.subTest(bridge_state=bridge_state):
                self.assertIn(f'"{bridge_state}"', source)

    def test_firmware_emits_contract_metadata_and_checks_publish_setup(self):
        source = FIRMWARE_PATH.read_text(encoding="utf-8")
        for field in EXPECTED_FIELDS:
            with self.subTest(field=field):
                self.assertIn(f'"{field}"', source)
        self.assertIn('sessionId = bootId + "-session-1"', source)
        self.assertIn("sequenceNumber = 0;", source)
        self.assertIn("sequenceNumber++;", source)
        self.assertIn("mqttBufferReady = client.setBufferSize(MQTT_BUFFER_SIZE)", source)
        self.assertIn("estimatedPacketSize > MQTT_BUFFER_SIZE", source)
        self.assertIn("if (client.publish(mqtt_topic, jsonString.c_str()))", source)
        self.assertIn("client.setSocketTimeout(MQTT_SOCKET_TIMEOUT_SEC)", source)
        self.assertIn("client.loop();", source)
        self.assertNotIn("delay(", source)

    def test_rejects_missing_field_and_invalid_source(self):
        missing_field = make_payload()
        del missing_field["boot_id"]
        with self.assertRaisesRegex(ValueError, "fields"):
            validate_payload(missing_field)

        invalid_source = make_payload()
        invalid_source["source"] = "mock"
        with self.assertRaisesRegex(ValueError, "invalid source"):
            validate_payload(invalid_source)

    def test_rejects_sensor_identity_mismatch(self):
        payload = make_payload("physical")
        payload["sensor"] = "ADXL345_Mock"
        with self.assertRaisesRegex(ValueError, "sensor"):
            validate_payload(payload)

    def test_rejects_session_and_publish_interval_mismatch(self):
        payload = make_payload()
        payload["session_id"] = "another-session"
        with self.assertRaisesRegex(ValueError, "derived from boot_id"):
            validate_payload(payload)

        payload = make_payload()
        payload["batch_publish_interval_ms"] = 1000
        with self.assertRaisesRegex(ValueError, "configured 2000 ms"):
            validate_payload(payload)

    def test_rejects_mismatched_sample_array_lengths(self):
        payload = make_payload()
        payload["sample_timestamps_us"].pop()
        with self.assertRaisesRegex(ValueError, "align one-to-one"):
            validate_payload(payload)

    def test_rejects_non_monotonic_timestamps(self):
        payload = make_payload()
        payload["sample_timestamps_us"][20] = payload["sample_timestamps_us"][19]
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            validate_payload(payload)

    def test_rejects_effective_rate_that_disagrees_with_timestamps(self):
        payload = make_payload()
        payload["effective_sampling_rate_hz"] = 49.0
        with self.assertRaisesRegex(ValueError, "does not match timestamps"):
            validate_payload(payload)

    def test_worst_width_timestamps_fit_configured_mqtt_buffer(self):
        payload = make_payload()
        max_timestamp = 0x7FFFFFFFFFFFFFFF
        first_timestamp = max_timestamp - 99 * 20_000
        payload["sample_timestamps_us"] = [
            first_timestamp + index * 20_000 for index in range(100)
        ]
        payload["readings"] = [
            generate_sample("LOOSE_BOLT", 3, index) for index in range(100)
        ]
        self.assertTrue(validate_payload(payload))
        self.assertLessEqual(estimated_mqtt_packet_size(payload), MQTT_BUFFER_SIZE)

    def test_rejects_non_finite_readings(self):
        payload = make_payload()
        payload["readings"][0]["x"] = math.nan
        with self.assertRaisesRegex(ValueError, "finite numeric"):
            validate_payload(payload)

    def test_rejects_physical_health_claim(self):
        payload = make_payload("physical")
        payload["bridge_state"] = "HEALTHY"
        with self.assertRaisesRegex(ValueError, "must not claim"):
            validate_payload(payload)

    def test_sequence_is_session_scoped_and_must_be_positive(self):
        first = make_payload()
        second = copy.deepcopy(first)
        second["sequence"] = 2
        self.assertTrue(validate_payload(first))
        self.assertTrue(validate_payload(second))

        second["sequence"] = 0
        with self.assertRaisesRegex(ValueError, "sequence is out of range"):
            validate_payload(second)


if __name__ == "__main__":
    unittest.main()
