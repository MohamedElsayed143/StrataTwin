import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.schemas import VibrationBatchPayload
from app.services.telemetry import TelemetryContractError, ingest_batch, resolve_source
from models.entities import VibrationBatch


def valid_payload(**overrides):
    payload = {
        "device_id": "ESP32_VIRTUAL_01",
        "sensor": "ADXL345_Mock",
        "session_id": "SESSION_TEST",
        "sequence": 1,
        "timestamp": 12345,
        "sampling_rate_hz": 50,
        "bridge_state": "HEALTHY",
        "readings": [
            {"x": 0.1, "y": -0.2, "z": 1.0},
            {"x": 0.2, "y": -0.1, "z": 1.1},
            {"x": 0.0, "y": 0.0, "z": 0.9},
            {"x": -0.1, "y": 0.1, "z": 1.0},
            {"x": 0.05, "y": 0.03, "z": 0.98},
        ],
    }
    payload.update(overrides)
    return payload


def test_valid_hardware_batch_and_implicit_virtual_source():
    payload = VibrationBatchPayload.model_validate(valid_payload())
    settings = Settings(
        DATABASE_URL="sqlite+pysqlite://",
        SIMULATION_DEVICE_IDS=["ESP32_VIRTUAL_01"],
    )
    result = resolve_source(payload, settings)
    assert result == "simulation"
    assert payload.sample_count is None
    assert len(payload.readings) == 5


@pytest.mark.parametrize(
    "payload",
    [
        {key: value for key, value in valid_payload().items() if key != "device_id"},
        valid_payload(source="other"),
        valid_payload(sampling_rate_hz=0),
        valid_payload(sampling_rate_hz=float("inf")),
        valid_payload(bridge_state="UNKNOWN"),
        valid_payload(readings=[]),
        valid_payload(sample_count=4),
        valid_payload(sequence=0),
        valid_payload(sequence="1"),
        valid_payload(sequence=4294967296),
        valid_payload(timestamp=-1),
        valid_payload(timestamp=4294967296),
        valid_payload(readings=[{"x": float("nan"), "y": 0, "z": 0}]),
        valid_payload(readings=[{"x": True, "y": 0, "z": 0}]),
    ],
)
def test_invalid_batch_contracts_are_rejected(payload):
    with pytest.raises(ValidationError):
        VibrationBatchPayload.model_validate(payload)


def test_unknown_device_requires_explicit_source():
    payload = VibrationBatchPayload.model_validate(
        valid_payload(device_id="physical-device")
    )
    settings = Settings(DATABASE_URL="sqlite+pysqlite://")
    with pytest.raises(TelemetryContractError, match="source is required"):
        resolve_source(payload, settings)


def test_physical_batch_requires_and_preserves_explicit_source(db_session):
    settings = Settings(DATABASE_URL="sqlite+pysqlite://")
    payload = VibrationBatchPayload.model_validate(
        valid_payload(
            device_id="physical-device",
            sensor="ADXL345_01",
            session_id="physical-session",
            source="physical",
        )
    )

    result = ingest_batch(db_session, payload, settings)

    assert result.batch.source == "physical"
    assert result.batch.session.source == "physical"


def test_duplicate_is_idempotent_and_sequence_gap_is_persisted(db_session):
    settings = Settings(DATABASE_URL="sqlite+pysqlite://")
    payload = VibrationBatchPayload.model_validate(valid_payload())

    first = ingest_batch(db_session, payload, settings)
    duplicate = ingest_batch(db_session, payload, settings)
    assert not first.duplicate
    assert duplicate.duplicate
    assert duplicate.batch.batch_id == first.batch.batch_id
    assert db_session.query(VibrationBatch).count() == 1
    assert first.batch.sample_count == 5
    assert len(first.batch.readings) == 5

    second = ingest_batch(
        db_session,
        VibrationBatchPayload.model_validate(valid_payload(sequence=2, timestamp=15000)),
        settings,
    )
    assert not second.duplicate
    assert second.sequence_gap is None

    gap = ingest_batch(
        db_session,
        VibrationBatchPayload.model_validate(valid_payload(sequence=4, timestamp=20000)),
        settings,
    )
    assert gap.sequence_gap == (3, 3)
    assert gap.batch.gap_start == 3
    assert gap.batch.gap_end == 3


def test_sequence_reset_is_not_mistaken_for_duplicate(db_session):
    settings = Settings(DATABASE_URL="sqlite+pysqlite://")
    first = VibrationBatchPayload.model_validate(valid_payload(sequence=9, timestamp=90000))
    reset = VibrationBatchPayload.model_validate(
        valid_payload(sequence=1, timestamp=1000, readings=[
            {"x": 0.4, "y": 0.1, "z": 1.0},
        ])
    )

    ingest_batch(db_session, first, settings)
    reset_result = ingest_batch(db_session, reset, settings)

    assert not reset_result.duplicate
    assert reset_result.batch.sequence_number == 1


def test_batch_must_reference_existing_matching_entities(db_session):
    settings = Settings(DATABASE_URL="sqlite+pysqlite://")
    ingest_batch(db_session, VibrationBatchPayload.model_validate(valid_payload()), settings)

    mismatched_device = VibrationBatchPayload.model_validate(
        valid_payload(
            sequence=2,
            device_id="another-device",
            timestamp=13000,
            source="simulation",
        )
    )
    with pytest.raises(TelemetryContractError, match="different device"):
        ingest_batch(db_session, mismatched_device, settings)


def test_database_foreign_keys_reject_unknown_batch_parents(db_session):
    row = VibrationBatch(
        device_id="missing-device",
        sensor_id="missing-sensor",
        session_id="missing-session",
        sequence_number=1,
        device_timestamp_ms=1,
        sampling_rate_hz=50,
        sample_count=1,
        readings=[{"x": 0.0, "y": 0.0, "z": 0.0}],
        source="simulation",
        payload_hash="a" * 64,
    )
    db_session.add(row)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
