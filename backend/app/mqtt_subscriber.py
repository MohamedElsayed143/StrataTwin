import json
import logging
from typing import Any

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from app.core.config import get_settings
from app.logging_config import configure_logging
from app.mqtt_client import create_mqtt_client
from app.schemas import VibrationBatchPayload
from app.services.telemetry import TelemetryContractError, ingest_batch
from database import SessionLocal


configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


def on_connect(
    client: mqtt.Client,
    userdata: Any,
    flags: Any,
    reason_code: Any,
    properties: Any,
) -> None:
    if reason_code == 0:
        client.subscribe(settings.MQTT_TOPIC, qos=settings.MQTT_QOS)
        logger.info(
            "mqtt_subscribed",
            extra={
                "event": "mqtt_subscribed",
                "broker": settings.MQTT_BROKER,
                "topic": settings.MQTT_TOPIC,
                "qos": settings.MQTT_QOS,
            },
        )
    else:
        logger.error(
            "mqtt_connection_rejected",
            extra={
                "event": "mqtt_connection_rejected",
                "reason_code": str(reason_code),
            },
        )


def on_disconnect(
    client: mqtt.Client,
    userdata: Any,
    disconnect_flags: Any,
    reason_code: Any,
    properties: Any,
) -> None:
    logger.warning(
        "mqtt_disconnected",
        extra={
            "event": "mqtt_disconnected",
            "reason_code": str(reason_code),
        },
    )


def process_payload(raw_payload: bytes) -> VibrationBatchPayload:
    try:
        decoded = raw_payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TelemetryContractError("MQTT payload must be valid UTF-8") from exc

    try:
        payload = VibrationBatchPayload.model_validate(json.loads(decoded))
    except json.JSONDecodeError as exc:
        raise TelemetryContractError("MQTT payload is not valid JSON") from exc
    except ValidationError as exc:
        raise TelemetryContractError(str(exc)) from exc

    return payload


def _acknowledge(client: mqtt.Client, message: Any) -> None:
    if message.qos == 0:
        return
    result = client.ack(message.mid, message.qos)
    if result != mqtt.MQTT_ERR_SUCCESS:
        logger.error(
            "mqtt_ack_failed",
            extra={
                "event": "mqtt_ack_failed",
                "message_id": message.mid,
                "result_code": result,
            },
        )


def on_message(client: mqtt.Client, userdata: Any, message: Any) -> None:
    try:
        payload = process_payload(message.payload)
        with SessionLocal() as db:
            result = ingest_batch(db, payload, settings)
        _acknowledge(client, message)
        logger.info(
            "mqtt_batch_handled",
            extra={
                "event": "mqtt_batch_handled",
                "topic": message.topic,
                "batch_id": result.batch.batch_id,
                "duplicate": result.duplicate,
                "session_id": result.batch.session_id,
                "sequence_number": result.batch.sequence_number,
            },
        )
    except TelemetryContractError as exc:
        _acknowledge(client, message)
        logger.warning(
            "mqtt_payload_rejected",
            extra={
                "event": "mqtt_payload_rejected",
                "topic": message.topic,
                "reason": str(exc),
            },
        )
    except Exception:
        logger.exception(
            "mqtt_batch_processing_failed",
            extra={
                "event": "mqtt_batch_processing_failed",
                "topic": message.topic,
            },
        )


client = create_mqtt_client()
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_message = on_message
