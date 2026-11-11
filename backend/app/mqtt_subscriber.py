 
import json
import math
import paho.mqtt.client as mqtt

from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from database import SessionLocal
from models.vibration import VibrationReading


MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "vibration/telemetry"


def validate_payload(payload):
    """Validate the received MQTT telemetry data."""

    if not isinstance(payload, dict):
        return False, "Message must be a JSON object."

    required_fields = [
        "sensor_id",
        "vibration_value",
        "status",
        "source",
        "session_id",
        "sequence_number"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in payload
    ]

    if missing_fields:
        return False, f"Missing fields: {missing_fields}"

    if not isinstance(payload["sensor_id"], str) or not payload["sensor_id"].strip():
        return False, "sensor_id must be a non-empty string."

    value = payload["vibration_value"]

    if isinstance(value, bool):
        return False, "vibration_value must be a number."

    try:
        value = float(value)
    except (ValueError, TypeError):
        return False, "vibration_value must be a number."

    if not math.isfinite(value):
        return False, "vibration_value must be a finite number."

    if not isinstance(payload["status"], str) or not payload["status"].strip():
        return False, "status must be a non-empty string."

    if payload["source"] not in ["simulation", "physical"]:
        return False, "source must be either 'simulation' or 'physical'."

    if not isinstance(payload["session_id"], str) or not payload["session_id"].strip():
        return False, "session_id must be a non-empty string."

    sequence = payload["sequence_number"]

    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        return False, "sequence_number must be a positive integer."

    return True, "Telemetry data is valid."


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("\nSUCCESS: Connected to Local MQTT Broker!")
        client.subscribe(MQTT_TOPIC)
        print(f"Subscribed to topic: {MQTT_TOPIC}")
    else:
        print(f"Connection failed with code: {rc}")


def on_message(client, userdata, msg):
    db = None

    try:
        raw_message = msg.payload.decode("utf-8", errors="replace")

        print("\n========== DEBUG MQTT ==========")
        print("TOPIC:", msg.topic)
        print("RAW MESSAGE:", repr(raw_message))
        print("================================")

        try:
            payload = json.loads(raw_message)
        except json.JSONDecodeError as e:
            print(f"INVALID JSON MESSAGE: {e}")
            print("Message was not saved.")
            return

        is_valid, validation_message = validate_payload(payload)

        if not is_valid:
            print("TELEMETRY VALIDATION FAILED:", validation_message)
            print("Message was not saved.")
            return

        print("TELEMETRY VALIDATION SUCCESSFUL!")
        print("RECEIVED DATA:", payload)

        sensor_id = payload["sensor_id"]
        session_id = payload["session_id"]
        sequence_number = payload["sequence_number"]

        db = SessionLocal()

        existing_msg = db.query(VibrationReading).filter(
            VibrationReading.sensor_id == sensor_id,
            VibrationReading.session_id == session_id,
            VibrationReading.sequence_number == sequence_number
        ).first()

        if existing_msg:
            print(
                f"DUPLICATE MESSAGE IGNORED: "
                f"session={session_id}, seq={sequence_number}"
            )
            return

        # Detect missing sequence numbers
        previous_max = db.query(
            func.max(VibrationReading.sequence_number)
        ).filter(
            VibrationReading.sensor_id == sensor_id,
            VibrationReading.session_id == session_id
        ).scalar()

        if previous_max is not None and sequence_number > previous_max + 1:
            missing_start = previous_max + 1
            missing_end = sequence_number - 1

            print(
                f"MISSING MESSAGES DETECTED: "
                f"session={session_id}, "
                f"missing sequence numbers {missing_start} to {missing_end}"
            )

        new_reading = VibrationReading(
            sensor_id=sensor_id,
            vibration_value=float(payload["vibration_value"]),
            status=payload["status"],
            source=payload["source"],
            session_id=session_id,
            sequence_number=sequence_number
        )

        db.add(new_reading)

        try:
            db.commit()
            print("SAVED TO DATABASE SUCCESSFULLY!")

        except IntegrityError:
            db.rollback()
            print(
                f"DUPLICATE MESSAGE IGNORED BY DATABASE: "
                f"session={session_id}, seq={sequence_number}"
            )

    except Exception as e:
        if db:
            db.rollback()

        print(f"ERROR PROCESSING MESSAGE: {e}")

    finally:
        if db:
            db.close()


client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
