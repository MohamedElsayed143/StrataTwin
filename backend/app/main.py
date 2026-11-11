from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models.vibration import VibrationReading
from models.entities import (
    Device,
    Sensor,
    TestSession,
    VibrationBatch,
    AnalysisResult,
    Alert
)
from app.schemas import VibrationCreate, VibrationResponse


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Vibration Telemetry Backend",
    version="1.0.0",
    description="Backend for vibration telemetry monitoring"
)


@app.get("/")
def read_root():
    return {
        "status": "success",
        "message": "Vibration Telemetry Backend is up and running!"
    }


# VIBRATION APIs

@app.post("/vibrations/", response_model=VibrationResponse)
def create_vibration(
    reading: VibrationCreate,
    db: Session = Depends(get_db)
):
    source = reading.source or "simulation"

    if source not in ("simulation", "physical"):
        raise HTTPException(
            status_code=400,
            detail="Source must be simulation or physical."
        )

    db_reading = VibrationReading(
        sensor_id=reading.sensor_id,
        vibration_value=reading.vibration_value,
        status=reading.status,
        source=source,
        session_id=reading.session_id,
        sequence_number=reading.sequence_number
    )

    db.add(db_reading)

    try:
        db.commit()
        db.refresh(db_reading)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Could not save vibration reading. Check duplicate data or invalid references."
        )

    return db_reading


@app.get("/vibrations/latest", response_model=VibrationResponse)
def get_latest_vibration(db: Session = Depends(get_db)):
    latest_reading = (
        db.query(VibrationReading)
        .order_by(VibrationReading.id.desc())
        .first()
    )

    if not latest_reading:
        raise HTTPException(
            status_code=404,
            detail="No vibration readings available."
        )

    return latest_reading


@app.get("/vibrations/")
def get_all_vibrations(db: Session = Depends(get_db)):
    return (
        db.query(VibrationReading)
        .order_by(VibrationReading.id.desc())
        .all()
    )


# SESSIONS APIs

@app.get("/sessions/")
def get_all_sessions(db: Session = Depends(get_db)):
    sessions = (
        db.query(TestSession)
        .order_by(TestSession.id.desc())
        .all()
    )

    return [
        {
            "id": session.id,
            "session_id": session.session_id,
            "device_id": session.device_id,
            "source": session.source,
            "status": session.status,
            "started_at": session.started_at,
            "ended_at": session.ended_at
        }
        for session in sessions
    ]


@app.post("/sessions/")
def create_session(
    session_data: dict,
    db: Session = Depends(get_db)
):
    session_id = session_data.get("session_id")
    source = session_data.get("source", "simulation")

    if not session_id:
        raise HTTPException(
            status_code=400,
            detail="session_id is required."
        )

    if source not in ("simulation", "physical"):
        raise HTTPException(
            status_code=400,
            detail="Source must be simulation or physical."
        )

    new_session = TestSession(
        session_id=session_id,
        device_id=session_data.get("device_id"),
        source=source,
        status="active"
    )

    db.add(new_session)

    try:
        db.commit()
        db.refresh(new_session)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Could not create test session. Check session data."
        )

    return {
        "message": "Test session created successfully!",
        "session_id": new_session.session_id,
        "device_id": new_session.device_id,
        "source": new_session.source,
        "status": new_session.status,
        "started_at": new_session.started_at
    }


@app.get("/api/sessions")
def get_sessions_api(db: Session = Depends(get_db)):
    sessions = (
        db.query(TestSession)
        .order_by(TestSession.id.desc())
        .all()
    )

    data = [
        {
            "id": session.id,
            "session_id": session.session_id,
            "device_id": session.device_id,
            "source": session.source,
            "status": session.status,
            "started_at": session.started_at,
            "ended_at": session.ended_at
        }
        for session in sessions
    ]

    return {
        "status": "success",
        "count": len(data),
        "data": data
    }


# TELEMETRY HISTORY API

@app.get("/api/telemetry/history")
def get_telemetry_history(
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    readings = (
        db.query(VibrationReading)
        .order_by(VibrationReading.id.desc())
        .limit(limit)
        .all()
    )

    return {
        "status": "success",
        "count": len(readings),
        "data": readings
    }


# ANALYSIS RESULTS APIs

@app.get("/analysis-results/")
@app.get("/api/analysis/results")
def get_analysis_results(db: Session = Depends(get_db)):
    results = (
        db.query(AnalysisResult)
        .order_by(AnalysisResult.id.desc())
        .all()
    )

    return {
        "status": "success",
        "count": len(results),
        "data": results
    }


# ALERTS APIs

@app.get("/alerts/")
@app.get("/api/alerts")
def get_alerts(db: Session = Depends(get_db)):
    alerts = (
        db.query(Alert)
        .order_by(Alert.id.desc())
        .all()
    )

    return {
        "status": "success",
        "count": len(alerts),
        "data": alerts
    }


@app.get("/alerts/unacknowledged")
def get_unacknowledged_alerts(db: Session = Depends(get_db)):
    alerts = (
        db.query(Alert)
        .filter(Alert.is_acknowledged.is_(False))
        .order_by(Alert.id.desc())
        .all()
    )

    return {
        "status": "success",
        "count": len(alerts),
        "data": alerts
    }


# PAIR 2 - TEMPORARY MOCK ONLY

@app.post("/api/process-signal")
def process_signal(payload: dict):
    vibration_values = payload.get("vibration_values")

    if not isinstance(vibration_values, list) or not vibration_values:
        raise HTTPException(
            status_code=400,
            detail="vibration_values must be a non-empty list."
        )

    return {
        "status": "success",
        "message": "Temporary mock endpoint. Real Pair 2 integration is pending.",
        "received_samples": len(vibration_values),
        "processing_status": "mock",
        "dominant_frequency": None,
        "anomaly_detected": None
    }
