from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    device_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    sensors: Mapped[list["Sensor"]] = relationship(back_populates="device")
    sessions: Mapped[list["TestSession"]] = relationship(back_populates="device")
    batches: Mapped[list["VibrationBatch"]] = relationship(back_populates="device")


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sensor_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sensor_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    position_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    position_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    position_z: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    device: Mapped[Device] = relationship(back_populates="sensors")
    batches: Mapped[list["VibrationBatch"]] = relationship(back_populates="sensor")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="sensor")


class TestSession(Base):
    __tablename__ = "test_sessions"
    __table_args__ = (
        CheckConstraint(
            "source IN ('simulation', 'physical')",
            name="ck_test_sessions_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    device_id: Mapped[str | None] = mapped_column(
        ForeignKey("devices.device_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="simulation")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    condition: Mapped[str | None] = mapped_column(String(64), nullable=True)
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    device: Mapped[Device | None] = relationship(back_populates="sessions")
    batches: Mapped[list["VibrationBatch"]] = relationship(back_populates="session")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="session")


class VibrationBatch(Base):
    __tablename__ = "vibration_batches"
    __table_args__ = (
        CheckConstraint(
            "source IN ('simulation', 'physical')",
            name="ck_vibration_batches_source",
        ),
        CheckConstraint(
            "sequence_number > 0 AND sequence_number <= 4294967295",
            name="ck_vibration_batches_sequence",
        ),
        CheckConstraint(
            "device_timestamp_ms >= 0 AND device_timestamp_ms <= 4294967295",
            name="ck_vibration_batches_device_timestamp",
        ),
        CheckConstraint(
            "bridge_state IN ('HEALTHY', 'NORMAL_LOAD', 'WARNING_STRESS', 'CRITICAL_ANOMALY')",
            name="ck_vibration_batches_bridge_state",
        ),
        CheckConstraint("sampling_rate_hz > 0", name="ck_vibration_batches_rate"),
        CheckConstraint(
            "sampling_rate_hz <= 10000",
            name="ck_vibration_batches_rate_max",
        ),
        CheckConstraint(
            "sample_count > 0 AND sample_count <= 4096",
            name="ck_vibration_batches_count",
        ),
        UniqueConstraint("payload_hash", name="uq_vibration_batches_payload_hash"),
        Index(
            "ix_vibration_batches_session_sensor_received",
            "session_id",
            "sensor_id",
            "received_at",
        ),
        Index(
            "ix_vibration_batches_sensor_session_sequence",
            "sensor_id",
            "session_id",
            "sequence_number",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(
        String(36), unique=True, index=True, default=lambda: str(uuid4())
    )
    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sensor_id: Mapped[str] = mapped_column(
        ForeignKey("sensors.sensor_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[str] = mapped_column(
        ForeignKey("test_sessions.session_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sequence_number: Mapped[int] = mapped_column(BigInteger, nullable=False)
    device_timestamp_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sampling_rate_hz: Mapped[float] = mapped_column(Float, nullable=False)
    effective_sampling_rate_hz: Mapped[float | None] = mapped_column(Float, nullable=True)
    boot_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    clock_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    batch_publish_interval_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    dropped_samples: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    units: Mapped[str | None] = mapped_column(String(64), nullable=True)
    axis_orientation: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sample_timestamps_us: Mapped[list[int] | None] = mapped_column(JSON, nullable=True)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    readings: Mapped[list[dict[str, float]]] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    bridge_state: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    gap_start: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    gap_end: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    device: Mapped[Device] = relationship(back_populates="batches")
    sensor: Mapped[Sensor] = relationship(back_populates="batches")
    session: Mapped[TestSession] = relationship(back_populates="batches")
    analysis_results: Mapped[list["AnalysisResult"]] = relationship(
        back_populates="batch"
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("vibration_batches.batch_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    analysis_type: Mapped[str] = mapped_column(String(128), nullable=False)
    result_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    batch: Mapped[VibrationBatch] = relationship(back_populates="analysis_results")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sensor_id: Mapped[str | None] = mapped_column(
        ForeignKey("sensors.sensor_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        ForeignKey("test_sessions.session_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    alert_type: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(String(2000), nullable=False)
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    sensor: Mapped[Sensor | None] = relationship(back_populates="alerts")
    session: Mapped[TestSession | None] = relationship(back_populates="alerts")
