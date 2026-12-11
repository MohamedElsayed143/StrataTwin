import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from pydantic import ValidationError
from sqlalchemy import desc, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.logging_config import configure_logging
from app.schemas import (
    AlertResponse,
    AnalysisResponse,
    BatchIngestResponse,
    BatchResponse,
    ProcessSignalRequest,
    SensorResponse,
    SessionCreate,
    SessionResponse,
    VibrationBatchPayload,
    VibrationCreate,
    VibrationResponse,
    VibrationSeriesResponse,
)
from app.services.signal_processing import (
    CurrentSignalPipelineAdapter,
    ProcessorOutput,
    SignalProcessor,
    SignalProcessingUnavailable,
    build_processing_input,
    persist_analysis,
)
from app.services.telemetry import TelemetryContractError, ingest_batch
from database import Base, engine, get_db
from models.entities import Alert, AnalysisResult, Device, Sensor, TestSession, VibrationBatch
from models.vibration import VibrationReading


configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title="StrataTwin Telemetry API",
    version="2.0.0",
    description="Batch-oriented vibration telemetry API for StrataTwin.",
)


def _session_or_404(db: Session, session_id: str) -> TestSession:
    record = (
        db.query(TestSession)
        .filter(TestSession.session_id == session_id)
        .one_or_none()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return record


def _session_response(record: TestSession) -> SessionResponse:
    return SessionResponse(
        id=record.session_id,
        session_id=record.session_id,
        device_id=record.device_id,
        source=record.source,
        condition=record.condition,
        label=record.label or f"Session {record.session_id}",
        started=record.started_at,
        status=record.status,
        ended=record.ended_at,
    )


def _sensor_response(
    db: Session,
    sensor: Sensor,
    session_id: str,
) -> SensorResponse:
    latest = (
        db.query(VibrationBatch)
        .filter(
            VibrationBatch.sensor_id == sensor.sensor_id,
            VibrationBatch.session_id == session_id,
        )
        .order_by(desc(VibrationBatch.received_at), desc(VibrationBatch.id))
        .first()
    )
    now = datetime.now(timezone.utc)
    last_seen = latest.received_at if latest else None
    if last_seen is not None and last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    online = (
        last_seen is not None
        and (now - last_seen).total_seconds() <= settings.SENSOR_ONLINE_WINDOW_SECONDS
    )
    position = None
    if all(
        coordinate is not None
        for coordinate in (sensor.position_x, sensor.position_y, sensor.position_z)
    ):
        position = [sensor.position_x, sensor.position_y, sensor.position_z]

    return SensorResponse(
        id=sensor.sensor_id,
        position=position,
        status="online" if online else "offline",
        statusDetail=None if online else "No recent telemetry batch is available.",
        sampleRateHz=latest.sampling_rate_hz if latest else None,
        effectiveSampleRateHz=latest.effective_sampling_rate_hz if latest else None,
        sampleRateKind="target" if latest and latest.effective_sampling_rate_hz is None else "measured",
        lastSeen=last_seen,
        region=None,
        regionEvidence=False,
    )


def _analysis_for_session(db: Session, record: TestSession) -> AnalysisResponse:
    stored = (
        db.query(AnalysisResult)
        .join(VibrationBatch, AnalysisResult.batch_id == VibrationBatch.batch_id)
        .filter(VibrationBatch.session_id == record.session_id)
        .order_by(desc(AnalysisResult.created_at), desc(AnalysisResult.id))
        .first()
    )
    if stored is not None:
        try:
            return AnalysisResponse.model_validate(stored.result_data)
        except ValidationError as exc:
            logger.exception(
                "stored_analysis_contract_invalid",
                extra={
                    "event": "stored_analysis_contract_invalid",
                    "analysis_result_id": stored.id,
                },
            )
            raise HTTPException(
                status_code=500,
                detail="Stored analysis does not match the dashboard response contract.",
            ) from exc

    sensor_count = 0
    if record.device_id:
        sensor_count = (
            db.query(Sensor)
            .filter(Sensor.device_id == record.device_id)
            .count()
        )
    return AnalysisResponse(
        state="insufficient",
        reason="No completed signal-processing result is stored for this session.",
        channelsUsed=0,
        channelsTotal=sensor_count,
        dominantHz=None,
        baselineHz=None,
        shiftPct=None,
        localization={
            "supported": False,
            "region": None,
            "note": "No analysis or evidence-backed sensor localization is available.",
        },
    )


def _alert_response(record: Alert) -> AlertResponse:
    kind = "sensor" if record.alert_type.lower().startswith("sensor") else "structural"
    return AlertResponse(
        id=str(record.id),
        kind=kind,
        severity=record.severity,
        title=record.title,
        detail=record.message,
        time=record.created_at,
    )


def get_signal_processor() -> SignalProcessor:
    return CurrentSignalPipelineAdapter()


def _process_stored_batch(
    db: Session,
    batch_id: str,
    axis: str,
    processor: SignalProcessor,
) -> ProcessorOutput:
    batch = (
        db.query(VibrationBatch)
        .filter(VibrationBatch.batch_id == batch_id)
        .one_or_none()
    )
    if batch is None:
        raise HTTPException(status_code=404, detail="Vibration batch not found.")
    if batch.sample_count < 16:
        raise HTTPException(
            status_code=422,
            detail=(
                "The current signal pipeline requires at least 16 uniformly "
                "timestamped samples; this batch contains fewer samples."
            ),
        )
    try:
        output = processor.analyze(build_processing_input(batch, axis))
        result = persist_analysis(db, batch, output)
    except SignalProcessingUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    logger.info(
        "analysis_persisted",
        extra={
            "event": "analysis_persisted",
            "batch_id": batch.batch_id,
            "analysis_result_id": result.id,
            "status": result.status,
        },
    )
    return output


@app.get("/")
def read_root():
    return {"status": "success", "message": "StrataTwin Telemetry API is running."}


@app.get("/health/live")
def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.exception("database_readiness_failed", extra={"event": "database_readiness_failed"})
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "database": "unavailable"},
        ) from exc
    return {
        "status": "ready",
        "database": "available",
        "mqtt_subscriber": "separate_process; health is reported in subscriber logs",
    }


@app.post(
    "/api/batches",
    response_model=BatchIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_batch(
    payload: VibrationBatchPayload,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        result = ingest_batch(db, payload, settings)
    except TelemetryContractError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except IntegrityError as exc:
        db.rollback()
        logger.exception("batch_persistence_conflict", extra={"event": "batch_persistence_conflict"})
        raise HTTPException(
            status_code=409,
            detail="Batch references conflict with registered device, sensor, or session data.",
        ) from exc
    batch = result.batch
    if result.duplicate:
        response.status_code = status.HTTP_200_OK
    return BatchIngestResponse(
        batchId=batch.batch_id,
        duplicate=result.duplicate,
        sequenceGap=result.sequence_gap,
        receivedAt=batch.received_at,
    )


@app.get("/api/batches/{batch_id}", response_model=BatchResponse)
def get_batch(batch_id: str, db: Session = Depends(get_db)):
    batch = (
        db.query(VibrationBatch)
        .filter(VibrationBatch.batch_id == batch_id)
        .one_or_none()
    )
    if batch is None:
        raise HTTPException(status_code=404, detail="Vibration batch not found.")
    return BatchResponse(
        batchId=batch.batch_id,
        deviceId=batch.device_id,
        sensorId=batch.sensor_id,
        sessionId=batch.session_id,
        source=batch.source,
        sequence=batch.sequence_number,
        deviceTimestampMs=batch.device_timestamp_ms,
        samplingRateHz=batch.sampling_rate_hz,
        effectiveSamplingRateHz=batch.effective_sampling_rate_hz,
        bootId=batch.boot_id,
        clockModel=batch.clock_model,
        batchPublishIntervalMs=batch.batch_publish_interval_ms,
        droppedSamples=batch.dropped_samples,
        units=batch.units,
        axisOrientation=batch.axis_orientation,
        sampleTimestampsUs=batch.sample_timestamps_us,
        sampleCount=batch.sample_count,
        readings=batch.readings,
        bridgeState=batch.bridge_state,
        receivedAt=batch.received_at,
        sequenceGap=(
            (batch.gap_start, batch.gap_end)
            if batch.gap_start is not None and batch.gap_end is not None
            else None
        ),
    )


@app.post("/api/batches/{batch_id}/process", response_model=AnalysisResponse)
def process_batch(
    batch_id: str,
    axis: Literal["x", "y", "z"] = Query(default="x"),
    db: Session = Depends(get_db),
    processor: SignalProcessor = Depends(get_signal_processor),
):
    output = _process_stored_batch(db, batch_id, axis, processor)
    return output.analysis


@app.post("/api/process-signal", response_model=AnalysisResponse)
def process_signal(
    request: ProcessSignalRequest,
    db: Session = Depends(get_db),
    processor: SignalProcessor = Depends(get_signal_processor),
):
    return _process_stored_batch(db, request.batch_id, request.axis, processor).analysis


@app.get("/api/sessions", response_model=list[SessionResponse])
@app.get("/sessions/", response_model=list[SessionResponse], include_in_schema=False)
def get_sessions(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(TestSession)
        .order_by(desc(TestSession.started_at), desc(TestSession.id))
        .limit(limit)
        .all()
    )
    return [_session_response(record) for record in sessions]


@app.post(
    "/api/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
)
@app.post("/sessions/", response_model=SessionResponse, include_in_schema=False)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    if db.query(TestSession).filter(TestSession.session_id == payload.session_id).first():
        raise HTTPException(status_code=409, detail="Session already exists.")
    if payload.device_id and not db.query(Device).filter(
        Device.device_id == payload.device_id
    ).first():
        raise HTTPException(status_code=404, detail="Device not found.")
    record = TestSession(
        session_id=payload.session_id,
        device_id=payload.device_id,
        source=payload.source,
        condition=payload.condition,
        label=payload.label,
        status="active",
    )
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Session conflicts with existing data.") from exc
    return _session_response(record)


@app.get(
    "/api/sessions/{session_id}/sensors",
    response_model=list[SensorResponse],
)
def get_session_sensors(session_id: str, db: Session = Depends(get_db)):
    record = _session_or_404(db, session_id)
    if record.device_id is None:
        return []
    sensors = (
        db.query(Sensor)
        .filter(Sensor.device_id == record.device_id)
        .order_by(Sensor.sensor_id)
        .all()
    )
    return [_sensor_response(db, sensor, session_id) for sensor in sensors]


@app.get(
    "/api/sessions/{session_id}/vibration",
    response_model=VibrationSeriesResponse,
)
def get_session_vibration(
    session_id: str,
    sensor: str = Query(min_length=1, max_length=128),
    axis: Literal["x", "y", "z"] = Query(default="x"),
    db: Session = Depends(get_db),
):
    _session_or_404(db, session_id)
    batch = (
        db.query(VibrationBatch)
        .filter(
            VibrationBatch.session_id == session_id,
            VibrationBatch.sensor_id == sensor,
        )
        .order_by(desc(VibrationBatch.received_at), desc(VibrationBatch.id))
        .first()
    )
    if batch is None:
        raise HTTPException(
            status_code=404,
            detail="No vibration batch exists for this session and sensor.",
        )
    return VibrationSeriesResponse(
        sensorId=batch.sensor_id,
        batchId=batch.batch_id,
        sampleRateHz=batch.sampling_rate_hz,
        unit=batch.units or "unknown",
        axis=axis,
        samples=[float(sample[axis]) for sample in batch.readings],
        source=batch.source,
        axisOrientation=batch.axis_orientation,
        bootId=batch.boot_id,
        sampleTimestampsUs=batch.sample_timestamps_us,
        effectiveSamplingRateHz=batch.effective_sampling_rate_hz,
        droppedSamples=batch.dropped_samples,
        receivedAt=batch.received_at,
        deviceTimestampMs=batch.device_timestamp_ms,
        sequence=batch.sequence_number,
    )


@app.get("/api/sessions/{session_id}/analysis", response_model=AnalysisResponse)
def get_session_analysis(session_id: str, db: Session = Depends(get_db)):
    record = _session_or_404(db, session_id)
    return _analysis_for_session(db, record)


@app.get("/api/sessions/{session_id}/alerts", response_model=list[AlertResponse])
def get_session_alerts(session_id: str, db: Session = Depends(get_db)):
    _session_or_404(db, session_id)
    alerts = (
        db.query(Alert)
        .filter(Alert.session_id == session_id)
        .order_by(desc(Alert.created_at), desc(Alert.id))
        .limit(settings.API_MAX_LIMIT)
        .all()
    )
    return [_alert_response(record) for record in alerts]


@app.post("/vibrations/", response_model=VibrationResponse, status_code=201)
def create_legacy_vibration(
    reading: VibrationCreate,
    db: Session = Depends(get_db),
):
    """Compatibility path; canonical MQTT telemetry is stored as VibrationBatch."""
    row = VibrationReading(**reading.model_dump())
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Vibration reading conflicts with existing data.") from exc
    return row


@app.get("/vibrations/latest", response_model=VibrationResponse)
def get_latest_legacy_vibration(db: Session = Depends(get_db)):
    row = db.query(VibrationReading).order_by(desc(VibrationReading.id)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="No legacy vibration readings available.")
    return row


@app.get("/vibrations/", response_model=list[VibrationResponse])
def get_legacy_vibrations(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    db: Session = Depends(get_db),
):
    return (
        db.query(VibrationReading)
        .order_by(desc(VibrationReading.id))
        .limit(limit)
        .all()
    )


@app.get("/api/telemetry/history", response_model=list[BatchResponse])
def get_telemetry_history(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    session_id: str | None = None,
    sensor: str | None = None,
    source: Literal["simulation", "physical"] | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(VibrationBatch)
    if session_id:
        query = query.filter(VibrationBatch.session_id == session_id)
    if sensor:
        query = query.filter(VibrationBatch.sensor_id == sensor)
    if source:
        query = query.filter(VibrationBatch.source == source)
    batches = (
        query.order_by(desc(VibrationBatch.received_at), desc(VibrationBatch.id))
        .limit(limit)
        .all()
    )
    return [
        BatchResponse(
            batchId=batch.batch_id,
            deviceId=batch.device_id,
            sensorId=batch.sensor_id,
            sessionId=batch.session_id,
            source=batch.source,
            sequence=batch.sequence_number,
            deviceTimestampMs=batch.device_timestamp_ms,
            samplingRateHz=batch.sampling_rate_hz,
            effectiveSamplingRateHz=batch.effective_sampling_rate_hz,
            bootId=batch.boot_id,
            clockModel=batch.clock_model,
            batchPublishIntervalMs=batch.batch_publish_interval_ms,
            droppedSamples=batch.dropped_samples,
            units=batch.units,
            axisOrientation=batch.axis_orientation,
            sampleTimestampsUs=batch.sample_timestamps_us,
            sampleCount=batch.sample_count,
            readings=batch.readings,
            bridgeState=batch.bridge_state,
            receivedAt=batch.received_at,
            sequenceGap=(
                (batch.gap_start, batch.gap_end)
                if batch.gap_start is not None and batch.gap_end is not None
                else None
            ),
        )
        for batch in batches
    ]


@app.get("/api/analysis/results")
@app.get("/analysis-results/", include_in_schema=False)
def get_analysis_results(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    db: Session = Depends(get_db),
):
    records = (
        db.query(AnalysisResult)
        .order_by(desc(AnalysisResult.created_at), desc(AnalysisResult.id))
        .limit(limit)
        .all()
    )
    return [{"id": row.id, "batch_id": row.batch_id, "status": row.status,
             "analysis_type": row.analysis_type, "result": row.result_data,
             "created_at": row.created_at} for row in records]


@app.get("/api/alerts")
@app.get("/alerts/", include_in_schema=False)
def get_alerts(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    db: Session = Depends(get_db),
):
    records = (
        db.query(Alert)
        .order_by(desc(Alert.created_at), desc(Alert.id))
        .limit(limit)
        .all()
    )
    return [_alert_response(record) for record in records]


@app.get("/alerts/unacknowledged")
def get_unacknowledged_alerts(
    limit: int = Query(
        default=settings.API_DEFAULT_LIMIT,
        ge=1,
        le=settings.API_MAX_LIMIT,
    ),
    db: Session = Depends(get_db),
):
    records = (
        db.query(Alert)
        .filter(Alert.is_acknowledged.is_(False))
        .order_by(desc(Alert.created_at), desc(Alert.id))
        .limit(limit)
        .all()
    )
    return [_alert_response(record) for record in records]
