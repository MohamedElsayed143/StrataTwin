 
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional


class VibrationCreate(BaseModel):
    sensor_id: str = Field(..., min_length=1)
    vibration_value: float
    status: str = Field(..., min_length=1)
    source: Optional[str] = "simulation"
    session_id: Optional[str] = None
    sequence_number: Optional[int] = Field(None, ge=1)


class VibrationResponse(VibrationCreate):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
