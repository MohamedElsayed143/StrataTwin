import json
import logging
import time
import uuid

import paho.mqtt.client as mqtt

from app.core.config import get_settings
from app.logging_config import configure_logging


logger = logging.getLogger(__name__)


def build_sample_payload() -> dict:
    return {
        "device_id": "ESP32_VIRTUAL_01",
        "sensor": "ADXL345_Mock",
        "session_id": f"manual-{uuid.uuid4()}",
        "sequence": 1,
        "timestamp": time.monotonic_ns() // 1_000_000,
        "sampling_rate_hz": 50,
        "bridge_state": "HEALTHY",
        "source": "simulation",
        "readings": [
            {"x": 0.02, "y": -0.01, "z": 1.01},
            {"x": 0.03, "y": 0.00, "z": 0.99},
            {"x": -0.01, "y": 0.02, "z": 1.00},
            {"x": 0.00, "y": -0.02, "z": 1.02},
            {"x": -0.02, "y": 0.01, "z": 0.98},
        ],
    }


def main() -> int:
    configure_logging()
    settings = get_settings()
    payload = build_sample_payload()
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"stratatwin-manual-publisher-{uuid.uuid4()}",
    )
    try:
        client.connect(settings.MQTT_BROKER, settings.MQTT_PORT, keepalive=60)
        client.loop_start()
        info = client.publish(
            settings.MQTT_TOPIC,
            json.dumps(payload),
            qos=settings.MQTT_QOS,
        )
        info.wait_for_publish()
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            logger.error(
                "manual_publish_failed",
                extra={"event": "manual_publish_failed", "result_code": info.rc},
            )
            return 1
        logger.info(
            "manual_publish_completed",
            extra={
                "event": "manual_publish_completed",
                "topic": settings.MQTT_TOPIC,
                "session_id": payload["session_id"],
                "sequence_number": payload["sequence"],
            },
        )
        return 0
    except Exception:
        logger.exception("manual_publish_failed", extra={"event": "manual_publish_failed"})
        return 1
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
