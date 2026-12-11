"""Backend-neutral, review-proposal interface for structured signal input."""

from dataclasses import asdict, dataclass, field
import json
import logging
import math
from typing import Any, Mapping, Optional, Sequence

import numpy as np

from baseline import BaselineSourceMismatch, evaluate_features
from errors import InsufficientDataError, InsufficientSignalError, InvalidDataError
from feature_extraction import extract_features
from fft_psd_analysis import calculate_fft, calculate_psd
from preprocessing import preprocess_signal, required_sample_count


VALID_SOURCES = {"simulation", "physical"}
AXES = {"x", "y", "z"}
KNOWN_BACKEND_BATCH_SIZE = 5
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProcessingInput:
    """Proposed structured input; not an adopted Backend DTO contract.

    Each item in ``samples`` is an ordered XYZ mapping with keys ``x``, ``y``,
    and ``z``. No per-sample timestamps are synthesized or consumed.
    """

    samples: Sequence[Mapping[str, Any]]
    source: str
    sampling_rate_hz: Optional[float] = None
    sampling_rate_validated: bool = False
    axis: str = "x"
    sensor_id: Optional[str] = None
    device_id: Optional[str] = None
    session_id: Optional[str] = None
    batch_id: Optional[str] = None
    batch_sequence: Optional[int] = None
    window_id: Optional[str] = None
    measurement_window_complete: bool = False
    measurement_unit: Optional[str] = None
    minimum_samples: Optional[int] = None
    minimum_duration_seconds: Optional[float] = None
    target_frequency_resolution_hz: Optional[float] = None
    baseline: Optional[Mapping[str, Any]] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProcessorOutput:
    status: str
    source: str
    sensor_id: Optional[str]
    device_id: Optional[str]
    session_id: Optional[str]
    batch_id: Optional[str]
    batch_sequence: Optional[int]
    window_id: Optional[str]
    axis: str
    sampling_rate_hz: Optional[float]
    sampling_rate_validated: bool
    sample_count: int
    measurement_unit: Optional[str]
    measurement_window_complete: bool
    analysis_requirements: Mapping[str, Any]
    features: Optional[Mapping[str, Any]] = None
    fft: Optional[Mapping[str, Any]] = None
    psd: Optional[Mapping[str, Any]] = None
    baseline_status: str = "NOT_CHECKED"
    anomaly_result: Optional[Mapping[str, Any]] = None
    errors: Sequence[str] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self):
        """Return a JSON-compatible output mapping."""
        result = asdict(self)
        result["errors"] = list(self.errors)
        return result


@dataclass(frozen=True)
class BatchSegment:
    """Proposed continuity metadata for an individual ordered batch."""

    samples: Sequence[Mapping[str, Any]]
    source: str
    device_id: Optional[str]
    sensor_id: Optional[str]
    session_id: Optional[str]
    window_id: Optional[str]
    sampling_rate_hz: Optional[float]
    sampling_rate_validated: bool
    batch_sequence: Optional[int]
    first_sample_sequence: Optional[int]
    last_sample_sequence: Optional[int]
    measurement_unit: Optional[str] = None
    batch_id: Optional[str] = None
    window_complete: bool = False


class BatchAggregationError(ValueError):
    """Raised when batch metadata cannot prove a continuous measurement window."""


def _output(
    request,
    status,
    sample_count,
    errors=(),
    features=None,
    fft=None,
    psd=None,
    baseline_status="NOT_CHECKED",
    anomaly_result=None,
):
    output_rate = request.sampling_rate_hz
    if output_rate is not None and not isinstance(output_rate, bool):
        try:
            output_rate = float(output_rate)
        except (TypeError, ValueError):
            output_rate = None
        if output_rate is not None and not math.isfinite(output_rate):
            output_rate = None
    try:
        output_metadata = dict(request.metadata)
        json.dumps(output_metadata, allow_nan=False)
    except (TypeError, ValueError):
        output_metadata = {}
    analysis_requirements = {}
    for name in (
        "minimum_samples",
        "minimum_duration_seconds",
        "target_frequency_resolution_hz",
    ):
        value = getattr(request, name)
        if isinstance(value, bool) or not isinstance(value, (int, float, np.number)):
            value = None
        elif not math.isfinite(float(value)):
            value = None
        analysis_requirements[name] = value

    return ProcessorOutput(
        status=status,
        source=request.source if isinstance(request.source, str) else None,
        sensor_id=request.sensor_id if isinstance(request.sensor_id, str) else None,
        device_id=request.device_id if isinstance(request.device_id, str) else None,
        session_id=request.session_id if isinstance(request.session_id, str) else None,
        batch_id=request.batch_id if isinstance(request.batch_id, str) else None,
        batch_sequence=request.batch_sequence,
        window_id=request.window_id if isinstance(request.window_id, str) else None,
        axis=request.axis if isinstance(request.axis, str) else None,
        sampling_rate_hz=output_rate,
        sampling_rate_validated=request.sampling_rate_validated is True,
        sample_count=sample_count,
        measurement_unit=request.measurement_unit,
        measurement_window_complete=request.measurement_window_complete is True,
        analysis_requirements=analysis_requirements,
        features=features,
        fft=fft,
        psd=psd,
        baseline_status=baseline_status,
        anomaly_result=anomaly_result,
        errors=tuple(errors),
        metadata=output_metadata,
    )


def _request_sample_count(request):
    try:
        return len(request.samples)
    except TypeError:
        return 0


def _selected_axis(samples, axis):
    if not isinstance(samples, Sequence):
        raise InvalidDataError("samples must be an ordered sequence.")
    if len(samples) == 0:
        raise InsufficientDataError("No samples were supplied.")

    values = []
    for index, sample in enumerate(samples):
        if not isinstance(sample, Mapping):
            raise InvalidDataError(
                f"Sample {index} must be an XYZ mapping with x, y, and z keys."
            )
        missing_axes = AXES - set(sample)
        if missing_axes:
            raise InvalidDataError(
                f"Sample {index} is missing axes: {sorted(missing_axes)}."
            )
        value = sample[axis]
        if isinstance(value, bool):
            raise InvalidDataError(f"Sample {index} axis {axis} must be numeric.")
        try:
            value = float(value)
        except (TypeError, ValueError) as exc:
            raise InvalidDataError(
                f"Sample {index} axis {axis} must be numeric."
            ) from exc
        if not math.isfinite(value):
            raise InvalidDataError(
                f"Sample {index} axis {axis} must be finite."
            )
        values.append(value)
    return np.asarray(values, dtype=float)


def _validate_sampling_rate(request):
    rate = request.sampling_rate_hz
    if rate is None:
        raise InsufficientDataError("A sampling_rate_hz value is required.")
    if isinstance(rate, bool):
        raise InvalidDataError("sampling_rate_hz must be positive and finite.")
    try:
        rate = float(rate)
    except (TypeError, ValueError) as exc:
        raise InvalidDataError(
            "sampling_rate_hz must be positive and finite."
        ) from exc
    if not math.isfinite(rate) or rate <= 0:
        raise InvalidDataError("sampling_rate_hz must be positive and finite.")
    if request.sampling_rate_validated is not True:
        raise InsufficientDataError(
            "Uniform sampling at the supplied rate must be confirmed before "
            "frequency analysis."
        )
    return rate


class SignalProcessor:
    """Process one complete structured measurement window without Backend dependencies."""

    def process(self, request: ProcessingInput) -> ProcessorOutput:
        if not isinstance(request, ProcessingInput):
            raise TypeError("request must be a ProcessingInput instance.")

        try:
            return self._process(request)
        except InsufficientSignalError as exc:
            return _output(
                request,
                "INSUFFICIENT_SIGNAL",
                exc.sample_count,
                errors=[str(exc)],
                features={"rms": exc.signal_rms},
                baseline_status="NOT_CHECKED",
            )
        except InsufficientDataError as exc:
            return _output(
                request,
                "INSUFFICIENT_DATA",
                _request_sample_count(request),
                errors=[str(exc)],
                baseline_status="NOT_CHECKED",
            )
        except InvalidDataError as exc:
            return _output(
                request,
                "INVALID_DATA",
                _request_sample_count(request),
                errors=[str(exc)],
                baseline_status="NOT_CHECKED",
            )
        except Exception as exc:
            logger.exception(
                "Unexpected structured signal-processing failure",
                extra={
                    "event": "structured_processing_error",
                    "source": request.source,
                    "sensor_id": request.sensor_id,
                    "axis": request.axis,
                },
            )
            return _output(
                request,
                "PROCESSING_ERROR",
                _request_sample_count(request),
                errors=[str(exc)],
                baseline_status="NOT_CHECKED",
            )

    def _process(self, request):
        if not isinstance(request.source, str) or request.source not in VALID_SOURCES:
            raise InvalidDataError(
                "source must be either 'simulation' or 'physical'."
            )
        if not isinstance(request.axis, str) or request.axis not in AXES:
            raise InvalidDataError("axis must be one of x, y, or z.")
        if not isinstance(request.metadata, Mapping):
            raise InvalidDataError("metadata must be a mapping.")
        try:
            json.dumps(request.metadata, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise InvalidDataError(
                "metadata must contain JSON-compatible finite values."
            ) from exc
        for field_name in (
            "sensor_id",
            "device_id",
            "session_id",
            "batch_id",
            "window_id",
            "measurement_unit",
        ):
            value = getattr(request, field_name)
            if value is not None and (
                not isinstance(value, str) or not value
            ):
                raise InvalidDataError(
                    f"{field_name} must be a non-empty string when supplied."
                )
        if request.batch_sequence is not None and (
            isinstance(request.batch_sequence, bool)
            or not isinstance(request.batch_sequence, int)
        ):
            raise InvalidDataError("batch_sequence must be an integer.")

        values = _selected_axis(request.samples, request.axis)
        sampling_rate_hz = _validate_sampling_rate(request)

        if request.measurement_window_complete is not True:
            raise InsufficientDataError(
                "The supplied samples are not marked as a complete measurement "
                "window; batches are not combined implicitly."
            )
        if len(values) <= KNOWN_BACKEND_BATCH_SIZE:
            raise InsufficientDataError(
                "A five-sample Backend batch is not sufficient for this "
                "frequency-analysis interface; provide a complete window with "
                "an explicit duration or target frequency resolution."
            )
        if (
            request.minimum_duration_seconds is None
            and request.target_frequency_resolution_hz is None
        ):
            raise InsufficientDataError(
                "Specify a minimum_duration_seconds or "
                "target_frequency_resolution_hz for the requested analysis."
            )

        try:
            minimum_count = required_sample_count(
                sampling_rate_hz,
                minimum_samples=request.minimum_samples,
                minimum_duration_seconds=request.minimum_duration_seconds,
                target_frequency_resolution_hz=(
                    request.target_frequency_resolution_hz
                ),
            )
        except (TypeError, ValueError, OverflowError) as exc:
            raise InvalidDataError(
                f"Invalid analysis requirement: {exc}"
            ) from exc
        if len(values) < minimum_count:
            raise InsufficientDataError(
                f"Received {len(values)} samples; {minimum_count} are required "
                "by the requested analysis constraints."
            )

        centered_signal = preprocess_signal(values)
        features = extract_features(
            centered_signal,
            sampling_rate_hz,
            axis=request.axis,
        )
        fft_frequencies, fft_amplitudes = calculate_fft(
            centered_signal,
            sampling_rate_hz,
        )
        psd_frequencies, power_density = calculate_psd(
            centered_signal,
            sampling_rate_hz,
        )
        fft = {
            "frequencies_hz": fft_frequencies.tolist(),
            "amplitudes": fft_amplitudes.tolist(),
        }
        psd = {
            "frequencies_hz": psd_frequencies.tolist(),
            "power_density": power_density.tolist(),
        }

        baseline_status = "BASELINE_UNAVAILABLE"
        anomaly_result = None
        errors = []
        if request.baseline is not None:
            if not isinstance(request.baseline, Mapping):
                baseline_status = "INVALID_BASELINE"
                errors.append("baseline must be a mapping.")
                return _output(
                    request,
                    "OK",
                    len(values),
                    errors=errors,
                    features=features,
                    fft=fft,
                    psd=psd,
                    baseline_status=baseline_status,
                    anomaly_result=None,
                )
            identity_fields = ("device_id", "sensor_id", "measurement_unit")
            unmatched_identity = [
                field_name
                for field_name in identity_fields
                if getattr(request, field_name) is not None
                and request.baseline.get(field_name) != getattr(request, field_name)
            ]
            if unmatched_identity:
                baseline_status = "IDENTITY_MISMATCH"
                errors.append(
                    "Baseline does not identify the matching "
                    + ", ".join(unmatched_identity)
                    + "."
                )
            else:
                try:
                    outcome = evaluate_features(
                        features,
                        source=request.source,
                        baseline=request.baseline,
                        axis=request.axis,
                    )
                except BaselineSourceMismatch as exc:
                    baseline_status = "SOURCE_OR_AXIS_MISMATCH"
                    errors.append(str(exc))
                except (KeyError, TypeError, ValueError) as exc:
                    baseline_status = "INVALID_BASELINE"
                    errors.append(str(exc))
                else:
                    baseline_status = "AVAILABLE"
                    anomaly_result = {
                        "status": outcome["status"],
                        "flagged_features": outcome["flagged_features"],
                        "comparison": outcome["baseline_comparison"],
                    }

        return _output(
            request,
            "OK",
            len(values),
            errors=errors,
            features=features,
            fft=fft,
            psd=psd,
            baseline_status=baseline_status,
            anomaly_result=anomaly_result,
        )


def aggregate_contiguous_batches(
    batches: Sequence[BatchSegment],
    *,
    axis="x",
    minimum_samples=None,
    minimum_duration_seconds=None,
    target_frequency_resolution_hz=None,
    baseline=None,
):
    """Combine batches only when proposed metadata proves one continuous window."""
    if not isinstance(batches, Sequence) or len(batches) < 2:
        raise BatchAggregationError("At least two ordered batches are required.")
    if any(not isinstance(batch, BatchSegment) for batch in batches):
        raise BatchAggregationError("Every batch must be a BatchSegment.")

    first = batches[0]
    required_ids = ("device_id", "sensor_id", "session_id", "window_id")
    for field_name in required_ids:
        value = getattr(first, field_name)
        if not isinstance(value, str) or not value:
            raise BatchAggregationError(f"{field_name} is required for aggregation.")
    if not isinstance(first.source, str) or first.source not in VALID_SOURCES:
        raise BatchAggregationError("Batch source must be simulation or physical.")
    if first.sampling_rate_validated is not True:
        raise BatchAggregationError(
            "A confirmed uniform sampling rate is required for aggregation."
        )
    try:
        expected_rate = float(first.sampling_rate_hz)
    except (TypeError, ValueError) as exc:
        raise BatchAggregationError(
            "A finite positive sampling rate is required."
        ) from exc
    if (
        first.sampling_rate_hz is None
        or isinstance(first.sampling_rate_hz, bool)
        or not math.isfinite(expected_rate)
        or expected_rate <= 0
    ):
        raise BatchAggregationError("A finite positive sampling rate is required.")

    all_samples = []
    previous_batch_sequence = None
    previous_sample_sequence = None

    for index, batch in enumerate(batches):
        for field_name in required_ids:
            if getattr(batch, field_name) != getattr(first, field_name):
                raise BatchAggregationError(
                    f"Batches have incompatible {field_name} metadata."
                )
        if batch.source != first.source:
            raise BatchAggregationError("Batches have incompatible data sources.")
        if batch.measurement_unit != first.measurement_unit:
            raise BatchAggregationError(
                "Batches have incompatible measurement units."
            )
        try:
            batch_rate = float(batch.sampling_rate_hz)
        except (TypeError, ValueError) as exc:
            raise BatchAggregationError(
                "Batches require the same confirmed sampling rate."
            ) from exc
        if (
            batch.sampling_rate_validated is not True
            or batch.sampling_rate_hz is None
            or isinstance(batch.sampling_rate_hz, bool)
            or not math.isfinite(batch_rate)
            or not math.isclose(
                batch_rate,
                expected_rate,
                rel_tol=0.0,
                abs_tol=1e-9,
            )
        ):
            raise BatchAggregationError(
                "Batches require the same confirmed sampling rate."
            )
        if (
            isinstance(batch.batch_sequence, bool)
            or not isinstance(batch.batch_sequence, int)
        ):
            raise BatchAggregationError("batch_sequence must be an integer.")
        if (
            isinstance(batch.first_sample_sequence, bool)
            or not isinstance(batch.first_sample_sequence, int)
            or isinstance(batch.last_sample_sequence, bool)
            or not isinstance(batch.last_sample_sequence, int)
        ):
            raise BatchAggregationError(
                "First and last sample sequence numbers are required."
            )
        if previous_batch_sequence is not None:
            if batch.batch_sequence != previous_batch_sequence + 1:
                raise BatchAggregationError("Batch sequence is not continuous.")
            if batch.first_sample_sequence != previous_sample_sequence + 1:
                raise BatchAggregationError("Sample sequence is not continuous.")
        if not isinstance(batch.window_complete, bool):
            raise BatchAggregationError("window_complete must be a boolean.")
        if index < len(batches) - 1 and batch.window_complete:
            raise BatchAggregationError(
                "Only the final batch may close the measurement window."
            )
        if index == len(batches) - 1 and not batch.window_complete:
            raise BatchAggregationError(
                "The final batch must explicitly mark the measurement window complete."
            )

        try:
            batch_sample_count = len(batch.samples)
        except TypeError as exc:
            raise BatchAggregationError(
                f"Batch {index} samples must be an ordered sequence."
            ) from exc
        if (
            batch.last_sample_sequence - batch.first_sample_sequence + 1
            != batch_sample_count
        ):
            raise BatchAggregationError(
                "Sample sequence range does not match the batch sample count."
            )
        try:
            _selected_axis(batch.samples, axis)
        except (InvalidDataError, InsufficientDataError) as exc:
            raise BatchAggregationError(
                f"Batch {index} has invalid sample data: {exc}"
            ) from exc
        all_samples.extend(dict(sample) for sample in batch.samples)
        previous_batch_sequence = batch.batch_sequence
        previous_sample_sequence = batch.last_sample_sequence

    return ProcessingInput(
        samples=all_samples,
        source=first.source,
        sampling_rate_hz=expected_rate,
        sampling_rate_validated=True,
        axis=axis,
        sensor_id=first.sensor_id,
        device_id=first.device_id,
        session_id=first.session_id,
        batch_sequence=batches[-1].batch_sequence,
        window_id=first.window_id,
        measurement_window_complete=True,
        measurement_unit=first.measurement_unit,
        minimum_samples=minimum_samples,
        minimum_duration_seconds=minimum_duration_seconds,
        target_frequency_resolution_hz=target_frequency_resolution_hz,
        baseline=baseline,
        metadata={
            "aggregated_batch_ids": [batch.batch_id for batch in batches],
            "batch_count": len(batches),
            "first_sample_sequence": batches[0].first_sample_sequence,
            "last_sample_sequence": batches[-1].last_sample_sequence,
        },
    )
