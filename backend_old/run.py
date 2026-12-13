import logging
import sys

from app.core.config import get_settings
from app.logging_config import configure_logging
from app.mqtt_subscriber import client


def main() -> int:
    configure_logging()
    logger = logging.getLogger(__name__)
    settings = get_settings()

    try:
        logger.info(
            "mqtt_starting",
            extra={
                "event": "mqtt_starting",
                "broker": settings.MQTT_BROKER,
                "port": settings.MQTT_PORT,
                "topic": settings.MQTT_TOPIC,
            },
        )
        client.connect(settings.MQTT_BROKER, settings.MQTT_PORT, keepalive=60)
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("mqtt_shutdown_requested", extra={"event": "mqtt_shutdown"})
        return 0
    except Exception:
        logger.exception("mqtt_process_failed", extra={"event": "mqtt_process_failed"})
        return 1
    finally:
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
