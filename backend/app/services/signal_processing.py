from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.schemas import AnalysisResponse
from models.entities import Alert, AnalysisResult, VibrationBatch


class SignalProcessingUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class ProcessingInput:
    batch_id: str
    source: str
    sampling_rate_hz: float
    axis: str
    unit: str | None
    samples: list[float]


class AlertDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["sensor", "structural"] = "structural"
    severity: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=255)
    detail: str = Field(min_length=1, max_length=2000)


class ProcessorOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_type: str = Field(min_length=1, max_length=128)
    analysis: AnalysisResponse
    alert_required: bool = False
    alert: AlertDecision | None = None

    def validate_alert_decision(self) -> "ProcessorOutput":
        if self.alert_required and self.alert is None:
            raise ValueError("alert details are required when alert_required is true")
        if not self.alert_required and self.alert is not None:
            raise ValueError("alert details must only be supplied for an explicit alert")
        return self


class SignalProcessor(Protocol):
    def analyze(self, data: ProcessingInput) -> ProcessorOutput:
        """Return a real analysis result or raise when processing cannot be performed."""


class CurrentSignalPipelineAdapter:
    """Boundary for the current offline CSV pipeline, which cannot process stored batches."""

    def analyze(self, data: ProcessingInput) -> ProcessorOutput:
        raise SignalProcessingUnavailable(
            "The available signal-processing branch exposes an offline CSV runner, "
            "requires at least 16 uniformly timestamped samples, and has no agreed "
            "physical baseline contract. This stored batch cannot be reported as analyzed."
        )


def build_processing_input(
    batch: VibrationBatch,
    axis: str,
) -> ProcessingInput:
    if axis not in ("x", "y", "z"):
        raise ValueError("axis must be one of x, y, or z")
    return ProcessingInput(
        batch_id=batch.batch_id,
        source=batch.source,
        sampling_rate_hz=batch.sampling_rate_hz,
        axis=axis,
        unit=None,
        samples=[float(sample[axis]) for sample in batch.readings],
    )


def persist_analysis(
    db: Session,
    batch: VibrationBatch,
    output: ProcessorOutput,
) -> AnalysisResult:
    output.validate_alert_decision()
    result = AnalysisResult(
        batch_id=batch.batch_id,
        analysis_type=output.analysis_type,
        result_data=output.analysis.model_dump(),
        status=output.analysis.state,
    )
    db.add(result)

    if output.alert_required and output.alert is not None:
        db.add(
            Alert(
                sensor_id=batch.sensor_id,
                session_id=batch.session_id,
                alert_type=output.alert.kind,
                title=output.alert.title,
                severity=output.alert.severity,
                message=output.alert.detail,
                is_acknowledged=False,
            )
        )

    db.commit()
    db.refresh(result)
    return result
