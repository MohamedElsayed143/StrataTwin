import importlib
import json

import pytest

from app.mqtt_subscriber import process_payload
from app.services.telemetry import TelemetryContractError


def test_current_hardware_payload_is_accepted():
    raw = json.dumps(
        {
            "device_id": "ESP32_VIRTUAL_01",
            "sensor": "ADXL345_Mock",
            "session_id": "SESSION_2026_01",
            "sequence": 1,
            "timestamp": 6936,
            "sampling_rate_hz": 50,
            "bridge_state": "HEALTHY",
            "source": "simulation",
            "boot_id": "boot-123",
            "clock_model": "esp32_boot_relative",
            "batch_publish_interval_ms": 2000,
            "dropped_samples": 0,
            "units": "simulation_units",
            "axis_orientation": "virtual_model_xyz",
            "effective_sampling_rate_hz": 50,
            "sample_timestamps_us": [i * 20000 for i in range(5)],
            "readings": [{"x": 0.02, "y": -0.01, "z": 1.01}] * 5,
        }
    ).encode()
    payload = process_payload(raw)
    assert payload.sensor_id == "ADXL345_Mock"
    assert payload.sequence_number == 1
    assert payload.device_timestamp_ms == 6936
    assert len(payload.readings) == 5
    assert payload.source == "simulation"
    assert payload.boot_id == "boot-123"
    assert payload.units == "simulation_units"


@pytest.mark.parametrize("raw", [b"\xff", b"{bad json"])
def test_invalid_mqtt_bytes_are_reported_as_contract_errors(raw):
    with pytest.raises(TelemetryContractError):
        process_payload(raw)


def test_manual_publisher_import_has_no_network_side_effect(monkeypatch):
    import paho.mqtt.client as mqtt

    def forbidden_client(*_args, **_kwargs):
        raise AssertionError("import must not construct or connect an MQTT client")

    monkeypatch.setattr(mqtt, "Client", forbidden_client)
    importlib.import_module("test_publisher")


def test_subscriber_startup_failure_returns_nonzero_without_broker(monkeypatch):
    import run

    class FailedClient:
        def connect(self, *_args, **_kwargs):
            raise OSError("test connection failure")

        def disconnect(self):
            return None

    monkeypatch.setattr(run, "client", FailedClient())
    assert run.main() == 1
