import math
from datetime import datetime
from typing import Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_validator,
    model_validator,
)


Source = Literal["simulation", "physical"]
Condition = Literal["healthy", "changed-stiffness"]
BridgeState = Literal[
    "HEALTHY",
    "NORMAL_LOAD",
    "WARNING_STRESS",
    "CRITICAL_ANOMALY",
]


class AxisReading(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: float
    y: float
    z: float

    @field_validator("x", "y", "z", mode="before")
    @classmethod
    def finite_numeric_sample(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("axis samples must be numeric values")
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("axis samples must be finite")
        return result


class VibrationBatchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    device_id: str = Field(min_length=1, max_length=128)
    sensor_id: str = Field(
        min_length=1,
        max_length=128,
        validation_alias=AliasChoices("sensor", "sensor_id"),
    )
    session_id: str = Field(min_length=1, max_length=128)
    sequence_number: StrictInt = Field(
        gt=0,
        le=4294967295,
        validation_alias=AliasChoices("sequence", "sequence_number"),
    )
    device_timestamp_ms: StrictInt = Field(
        ge=0,
        le=4294967295,
        validation_alias=AliasChoices("timestamp", "device_timestamp_ms"),
    )
    sampling_rate_hz: float = Field(gt=0, le=10000)
    effective_sampling_rate_hz: float | None = Field(default=None, gt=0, le=10000)
    bridge_state: BridgeState
    source: Source | None = None
    boot_id: str | None = Field(default=None, min_length=1, max_length=128)
    clock_model: str | None = Field(default=None, min_length=1, max_length=128)
    batch_publish_interval_ms: StrictInt | None = Field(default=None, ge=0, le=4294967295)
    dropped_samples: StrictInt | None = Field(default=None, ge=0, le=4294967295)
    units: str | None = Field(default=None, min_length=1, max_length=64)
    axis_orientation: str | None = Field(default=None, min_length=1, max_length=128)
    sample_timestamps_us: list[StrictInt] | None = None
    sample_count: StrictInt | None = Field(default=None, gt=0)
    readings: list[AxisReading] = Field(min_length=1, max_length=4096)

    @field_validator("device_id", "sensor_id", "session_id", mode="before")
    @classmethod
    def non_blank_identifier(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("identifier must be a non-empty string")
        return value.strip()

    @field_validator("sampling_rate_hz", mode="before")
    @classmethod
    def finite_sampling_rate(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("sampling_rate_hz must be numeric")
        result = float(value)
        if not math.isfinite(result) or result <= 0 or result > 10000:
            raise ValueError("sampling_rate_hz must be finite and in (0, 10000]")
        return result

    @field_validator("effective_sampling_rate_hz", mode="before")
    @classmethod
    def finite_effective_sampling_rate(cls, value):
        if value is None:
            return value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("effective_sampling_rate_hz must be numeric")
        result = float(value)
        if not math.isfinite(result) or result <= 0 or result > 10000:
            raise ValueError("effective_sampling_rate_hz must be finite and in (0, 10000]")
        return result

    @model_validator(mode="after")
    def validate_metadata_arrays(self):
        timestamps = self.sample_timestamps_us
        if timestamps is not None:
            if len(timestamps) != len(self.readings):
                raise ValueError("sample_timestamps_us length must equal readings length")
            if any(timestamp < 0 for timestamp in timestamps):
                raise ValueError("sample_timestamps_us values must be non-negative")
            if any(
                current < previous
                for previous, current in zip(timestamps, timestamps[1:])
            ):
                raise ValueError("sample_timestamps_us must be in nondecreasing order")
        return self

    @model_validator(mode="after")
    def sample_count_matches_payload(self):
        if self.sample_count is not None and self.sample_count != len(self.readings):
            raise ValueError("sample_count must equal the number of readings")
        return self


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=128)
    device_id: str | None = Field(default=None, min_length=1, max_length=128)
    source: Source
    condition: Condition | None = None
    label: str | None = Field(default=None, max_length=255)

    @field_validator("session_id", mode="before")
    @classmethod
    def non_blank_session_id(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("session_id must be a non-empty string")
        return value.strip()



class SessionResponse(BaseModel):
    id: str
    session_id: str
    device_id: str | None
    source: Source
    condition: str | None
    label: str
    started: datetime
    status: str
    ended: datetime | None


class SensorResponse(BaseModel):
    id: str
    position: list[float] | None
    status: Literal["online", "offline"]
    statusDetail: str | None
    sampleRateHz: float | None
    effectiveSampleRateHz: float | None = None
    sampleRateKind: Literal["target", "measured", "unknown"] = "unknown"
    lastSeen: datetime | None
    region: dict | None
    regionEvidence: bool


class VibrationSeriesResponse(BaseModel):
    sensorId: str
    batchId: str
    sampleRateHz: float
    unit: str
    axis: str
    samples: list[float]
    source: Source
    axisOrientation: str | None = None
    bootId: str | None = None
    sampleTimestampsUs: list[int] | None = None
    effectiveSamplingRateHz: float | None = None
    droppedSamples: int | None = None
    receivedAt: datetime
    deviceTimestampMs: int
    sequence: int


class AnalysisResponse(BaseModel):
    state: Literal["normal", "potential", "insufficient"]
    reason: str
    channelsUsed: int
    channelsTotal: int
    dominantHz: float | None
    baselineHz: float | None
    shiftPct: float | None
    localization: dict


class AlertResponse(BaseModel):
    id: str
    kind: Literal["sensor", "structural"]
    severity: str
    title: str
    detail: str
    time: datetime


class BatchIngestResponse(BaseModel):
    batchId: str
    duplicate: bool
    sequenceGap: tuple[int, int] | None
    receivedAt: datetime


class BatchResponse(BaseModel):
    batchId: str
    deviceId: str
    sensorId: str
    sessionId: str
    source: Source
    sequence: int
    deviceTimestampMs: int
    samplingRateHz: float
    effectiveSamplingRateHz: float | None = None
    bootId: str | None = None
    clockModel: str | None = None
    batchPublishIntervalMs: int | None = None
    droppedSamples: int | None = None
    units: str | None = None
    axisOrientation: str | None = None
    sampleTimestampsUs: list[int] | None = None
    sampleCount: int
    readings: list[AxisReading]
    bridgeState: BridgeState
    receivedAt: datetime
    sequenceGap: tuple[int, int] | None


class ProcessSignalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: str = Field(min_length=1, max_length=36)
    axis: Literal["x", "y", "z"] = "x"


class VibrationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensor_id: str = Field(min_length=1, max_length=128)
    vibration_value: float
    status: str = Field(min_length=1, max_length=64)
    source: Source = "simulation"
    session_id: str | None = Field(default=None, max_length=128)
    sequence_number: int | None = Field(default=None, ge=1)

    @field_validator("vibration_value", mode="before")
    @classmethod
    def finite_legacy_reading(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("vibration_value must be numeric")
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("vibration_value must be finite")
        return result

    @field_validator("sensor_id", "status", mode="before")
    @classmethod
    def non_blank_legacy_fields(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("value must be a non-empty string")
        return value.strip()


class VibrationResponse(VibrationCreate):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
