 
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    DateTime,
    UniqueConstraint
)
from datetime import datetime

from database import Base


class VibrationReading(Base):
    __tablename__ = "vibration_readings"

    id = Column(Integer, primary_key=True, index=True)

    sensor_id = Column(String, index=True)
    vibration_value = Column(Float)
    status = Column(String)
    source = Column(String, default="simulation")

    session_id = Column(String, nullable=True)
    sequence_number = Column(Integer, nullable=True)

    timestamp = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint(
            "sensor_id",
            "session_id",
            "sequence_number",
            name="uq_sensor_session_seq"
        ),
    )
