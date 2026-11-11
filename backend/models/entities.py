
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    JSON,
    CheckConstraint
)
from datetime import datetime

from database import Base


# 1. Devices Table
class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=True)
    device_type = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# 2. Sensors Table
class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String, unique=True, nullable=False, index=True)

    device_id = Column(
        String,
        ForeignKey("devices.device_id"),
        nullable=False
    )

    sensor_type = Column(String, nullable=True)
    location = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# 3. Test Sessions Table
class TestSession(Base):
    __tablename__ = "test_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, nullable=False, index=True)

    device_id = Column(
        String,
        ForeignKey("devices.device_id"),
        nullable=True
    )

    source = Column(String, nullable=False, default="simulation")
    status = Column(String, default="active")
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "source IN ('simulation', 'physical')",
            name="ck_test_session_source"
        ),
    )


# 4. Vibration Batches Table
class VibrationBatch(Base):
    __tablename__ = "vibration_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String, unique=True, nullable=False, index=True)

    sensor_id = Column(
        String,
        ForeignKey("sensors.sensor_id"),
        nullable=False
    )

    session_id = Column(
        String,
        ForeignKey("test_sessions.session_id"),
        nullable=False
    )

    source = Column(String, nullable=False)
    sample_count = Column(Integer, default=0)
    batch_data = Column(JSON, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "source IN ('simulation', 'physical')",
            name="ck_batch_source"
        ),
    )


# 5. Analysis Results Table
class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)

    batch_id = Column(
        String,
        ForeignKey("vibration_batches.batch_id"),
        nullable=False
    )

    analysis_type = Column(String, nullable=False)
    result_data = Column(JSON, nullable=True)
    status = Column(String, default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)


# 6. Alerts Table
class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    sensor_id = Column(
        String,
        ForeignKey("sensors.sensor_id"),
        nullable=True
    )

    session_id = Column(
        String,
        ForeignKey("test_sessions.session_id"),
        nullable=True
    )

    alert_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    message = Column(String, nullable=False)
    is_acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
