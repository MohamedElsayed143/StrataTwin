class SignalInputError(ValueError):
    """Base class for problems caused by the supplied signal data."""


class InvalidDataError(SignalInputError):
    """Input is malformed or violates the timestamp/sampling contract."""


class InsufficientDataError(SignalInputError):
    """Input does not contain enough samples for the requested analysis."""


class InsufficientSignalError(SignalInputError):
    """The signal has no oscillatory content above the configured quality floor."""

    def __init__(self, message, signal_rms, sample_count, sampling_rate_hz):
        super().__init__(message)
        self.signal_rms = signal_rms
        self.sample_count = sample_count
        self.sampling_rate_hz = sampling_rate_hz
