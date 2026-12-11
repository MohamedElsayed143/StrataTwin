from dataclasses import dataclass
from pathlib import Path
import sys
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
    axis_orientation: str | None = None
    boot_id: str | None = None
    sample_timestamps_us: list[int] | None = None
    effective_sampling_rate_hz: float | None = None
    sampling_rate_validated: bool = False
    measurement_window_complete: bool = False
    dropped_samples: int | None = None
    xyz_samples: list[dict[str, float]] | None = None
    sensor_id: str | None = None
    device_id: str | None = None
    session_id: str | None = None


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
    """Adapter to the callable Signal Processing interface."""

    def analyze(self, data: ProcessingInput) -> ProcessorOutput:
        signal_root = Path(__file__).resolve().parents[3] / "signal_processing"
        if str(signal_root) not in sys.path:
            sys.path.insert(0, str(signal_root))

        try:
            from processing_interface import ProcessingInput as PipelineInput
            from processing_interface import SignalProcessor as PipelineProcessor
        except ImportError as exc:
            raise SignalProcessingUnavailable(
                "The callable Signal Processing interface is unavailable."
            ) from exc

        timestamps = data.sample_timestamps_us
        uniform = False
        if (
            data.effective_sampling_rate_hz is not None
            and timestamps is not None
            and len(timestamps) == len(data.samples)
        ):
            uniform = _timestamps_are_uniform(timestamps)

        batch_samples = data.xyz_samples
        if batch_samples is None:
            batch_samples = [{"x": 0.0, "y": 0.0, "z": 0.0} for _ in data.samples]

        request = PipelineInput(
            samples=batch_samples,
            source=data.source,
            sampling_rate_hz=data.effective_sampling_rate_hz or data.sampling_rate_hz,
            sampling_rate_validated=uniform,
            axis=data.axis,
            sensor_id=data.sensor_id,
            device_id=data.device_id,
            session_id=data.session_id,
            batch_id=data.batch_id,
            batch_sequence=None,
            window_id=data.batch_id,
            measurement_unit=data.unit,
            measurement_window_complete=data.measurement_window_complete,
            minimum_samples=16,
            minimum_duration_seconds=1.0,
            baseline=None,
            metadata={
                "axis_orientation": data.axis_orientation,
                "boot_id": data.boot_id,
                "dropped_samples": data.dropped_samples,
            },
        )

        output = PipelineProcessor().process(request)
        status = str(output.status)
        baseline_status = str(output.baseline_status)
        if status in ("INSUFFICIENT_DATA", "INSUFFICIENT_SIGNAL", "INVALID_DATA"):
            return ProcessorOutput(
                analysis_type="vibration-frequency",
                analysis=AnalysisResponse(
                    state="insufficient",
                    reason=(
                        f"{'; '.join(output.errors) or 'Signal processing could not produce a valid analysis.'} "
                        "A source-matched baseline is unavailable."
                    ),
                    channelsUsed=1,
                    channelsTotal=1,
                    dominantHz=None,
                    baselineHz=None,
                    shiftPct=None,
                    localization={
                        "supported": False,
                        "region": None,
                        "note": "No evidence-backed sensor localization is available.",
                    },
                ),
                alert_required=False,
            )

        return ProcessorOutput(
            analysis_type="vibration-frequency",
            analysis=AnalysisResponse(
                state="insufficient",
                reason=f"Signal processing completed but {baseline_status} baseline is available; no anomaly result is claimed.",
                channelsUsed=1,
                channelsTotal=1,
                dominantHz=None,
                baselineHz=None,
                shiftPct=None,
                localization={
                    "supported": False,
                    "region": None,
                    "note": "No evidence-backed sensor localization is available.",
                },
            ),
            alert_required=False,
        )


def _timestamps_are_uniform(timestamps: list[int]) -> bool:
    if len(timestamps) < 2:
        return False
    differences = [
        current - previous
        for previous, current in zip(timestamps, timestamps[1:])
    ]
    if any(value <= 0 for value in differences):
        return False
    median = sorted(differences)[len(differences) // 2]
    if median <= 0:
        return False
    return all(abs(value - median) / median <= 0.01 for value in differences)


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
        unit=batch.units,
        samples=[float(sample[axis]) for sample in batch.readings],
        axis_orientation=batch.axis_orientation,
        boot_id=batch.boot_id,
        sample_timestamps_us=batch.sample_timestamps_us,
        effective_sampling_rate_hz=batch.effective_sampling_rate_hz,
        sampling_rate_validated=(
            batch.effective_sampling_rate_hz is not None
            and batch.sample_timestamps_us is not None
            and len(batch.sample_timestamps_us) == len(batch.readings)
        ),
        measurement_window_complete=len(batch.readings) >= 16,
        dropped_samples=batch.dropped_samples,
        xyz_samples=[dict(sample) for sample in batch.readings],
        sensor_id=batch.sensor_id,
        device_id=batch.device_id,
        session_id=batch.session_id,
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
