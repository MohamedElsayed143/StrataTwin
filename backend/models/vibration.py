from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class VibrationReading(Base):
    """Legacy one-value-per-row compatibility table; batches are canonical telemetry."""

    __tablename__ = "vibration_readings"
    __table_args__ = (
        CheckConstraint(
            "source IN ('simulation', 'physical')",
            name="ck_vibration_readings_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sensor_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    vibration_value: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="simulation")
    session_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    sequence_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
