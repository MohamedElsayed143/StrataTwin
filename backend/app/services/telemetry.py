import hashlib
import json
import logging
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.schemas import VibrationBatchPayload
from models.entities import Device, Sensor, TestSession, VibrationBatch


logger = logging.getLogger(__name__)


class TelemetryContractError(ValueError):
    pass


@dataclass(frozen=True)
class IngestResult:
    batch: VibrationBatch
    duplicate: bool

    @property
    def sequence_gap(self) -> tuple[int, int] | None:
        if self.batch.gap_start is None or self.batch.gap_end is None:
            return None
        return self.batch.gap_start, self.batch.gap_end


def resolve_source(payload: VibrationBatchPayload, settings: Settings) -> str:
    if payload.source is not None:
        return payload.source
    if payload.device_id in settings.SIMULATION_DEVICE_IDS:
        return "simulation"
    raise TelemetryContractError(
        "source is required unless the device is configured as a known simulation device"
    )


def _payload_hash(payload: VibrationBatchPayload, source: str) -> str:
    canonical = payload.model_dump(mode="json", exclude_none=True)
    canonical["source"] = source
    encoded = json.dumps(
        canonical,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _get_or_create_entities(
    db: Session,
    payload: VibrationBatchPayload,
    source: str,
) -> tuple[Device, Sensor, TestSession]:
    device = db.query(Device).filter(Device.device_id == payload.device_id).one_or_none()
    if device is None:
        device = Device(device_id=payload.device_id)
        db.add(device)
        db.flush()

    sensor = db.query(Sensor).filter(Sensor.sensor_id == payload.sensor_id).one_or_none()
    if sensor is None:
        sensor = Sensor(
            sensor_id=payload.sensor_id,
            device_id=payload.device_id,
        )
        db.add(sensor)
        db.flush()
    elif sensor.device_id != payload.device_id:
        raise TelemetryContractError(
            "sensor_id is already registered to a different device"
        )

    session = (
        db.query(TestSession)
        .filter(TestSession.session_id == payload.session_id)
        .one_or_none()
    )
    if session is None:
        session = TestSession(
            session_id=payload.session_id,
            device_id=payload.device_id,
            source=source,
            status="active",
            label=f"Session {payload.session_id}",
        )
        db.add(session)
        db.flush()
    else:
        if session.device_id not in (None, payload.device_id):
            raise TelemetryContractError(
                "session_id is already registered to a different device"
            )
        if session.source != source:
            raise TelemetryContractError(
                "batch source does not match the registered session source"
            )
        if session.device_id is None:
            session.device_id = payload.device_id
            db.flush()

    return device, sensor, session


def ingest_batch(
    db: Session,
    payload: VibrationBatchPayload,
    settings: Settings,
) -> IngestResult:
    if len(payload.readings) > settings.MAX_BATCH_SAMPLES:
        raise TelemetryContractError(
            f"batch exceeds MAX_BATCH_SAMPLES ({settings.MAX_BATCH_SAMPLES})"
        )

    source = resolve_source(payload, settings)
    payload_hash = _payload_hash(payload, source)
    existing = (
        db.query(VibrationBatch)
        .filter(VibrationBatch.payload_hash == payload_hash)
        .one_or_none()
    )
    if existing is not None:
        logger.info(
            "duplicate_batch_ignored",
            extra={
                "event": "duplicate_batch_ignored",
                "batch_id": existing.batch_id,
                "session_id": existing.session_id,
                "sequence_number": existing.sequence_number,
            },
        )
        return IngestResult(batch=existing, duplicate=True)

    device, sensor, session = _get_or_create_entities(db, payload, source)
    if session.device_id != device.device_id or sensor.device_id != device.device_id:
        raise TelemetryContractError(
            "batch device, sensor, and session must refer to the same device"
        )

    previous_max = (
        db.query(func.max(VibrationBatch.sequence_number))
        .filter(
            VibrationBatch.sensor_id == payload.sensor_id,
            VibrationBatch.session_id == payload.session_id,
        )
        .scalar()
    )
    gap_start = None
    gap_end = None
    if previous_max is not None and payload.sequence_number > previous_max + 1:
        gap_start = previous_max + 1
        gap_end = payload.sequence_number - 1
    elif previous_max is not None and payload.sequence_number <= previous_max:
        logger.warning(
            "non_monotonic_sequence",
            extra={
                "event": "non_monotonic_sequence",
                "sensor_id": payload.sensor_id,
                "session_id": payload.session_id,
                "sequence_number": payload.sequence_number,
                "previous_max": previous_max,
                "note": "The publisher may have rebooted or delivered an older batch.",
            },
        )

    batch = VibrationBatch(
        device_id=device.device_id,
        sensor_id=sensor.sensor_id,
        session_id=session.session_id,
        sequence_number=payload.sequence_number,
        device_timestamp_ms=payload.device_timestamp_ms,
        sampling_rate_hz=payload.sampling_rate_hz,
        effective_sampling_rate_hz=payload.effective_sampling_rate_hz,
        boot_id=payload.boot_id,
        clock_model=payload.clock_model,
        batch_publish_interval_ms=payload.batch_publish_interval_ms,
        dropped_samples=payload.dropped_samples,
        units=payload.units,
        axis_orientation=payload.axis_orientation,
        sample_timestamps_us=payload.sample_timestamps_us,
        sample_count=len(payload.readings),
        readings=[reading.model_dump() for reading in payload.readings],
        source=source,
        bridge_state=payload.bridge_state,
        payload_hash=payload_hash,
        gap_start=gap_start,
        gap_end=gap_end,
    )
    db.add(batch)

    try:
        db.commit()
        db.refresh(batch)
    except IntegrityError:
        db.rollback()
        duplicate = (
            db.query(VibrationBatch)
            .filter(VibrationBatch.payload_hash == payload_hash)
            .one_or_none()
        )
        if duplicate is None:
            raise
        logger.info(
            "duplicate_batch_ignored",
            extra={
                "event": "duplicate_batch_ignored",
                "batch_id": duplicate.batch_id,
                "session_id": duplicate.session_id,
                "sequence_number": duplicate.sequence_number,
            },
        )
        return IngestResult(batch=duplicate, duplicate=True)

    if gap_start is not None:
        logger.warning(
            "sequence_gap_detected",
            extra={
                "event": "sequence_gap_detected",
                "batch_id": batch.batch_id,
                "sensor_id": batch.sensor_id,
                "session_id": batch.session_id,
                "missing_start": gap_start,
                "missing_end": gap_end,
            },
        )
    else:
        logger.info(
            "batch_persisted",
            extra={
                "event": "batch_persisted",
                "batch_id": batch.batch_id,
                "sensor_id": batch.sensor_id,
                "session_id": batch.session_id,
                "sequence_number": batch.sequence_number,
                "sample_count": batch.sample_count,
                "source": batch.source,
            },
        )
    return IngestResult(batch=batch, duplicate=False)
