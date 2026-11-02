# StrataTwin --- Signal Processing Research & Analysis Plan

**Phase:** 0 --- Research & Planning\
**Issue:** Signal Processing Research\
**Status:** Research proposal (not yet experimentally validated)\
**Related hardware proposal:** ESP32-WROOM-32 + ADXL345 primary
accelerometer; optional MPU6050 secondary sensor

------------------------------------------------------------------------

## 1. Purpose

The purpose of signal processing in StrataTwin is to convert raw
vibration measurements from the bridge prototype into meaningful
features that can be compared with the bridge's healthy behavior.

The system should identify **changes in vibration behavior that may
indicate a structural anomaly**, such as a loosened connection or a
change in structural stiffness.

The system must not claim that a frequency shift alone proves a specific
defect or predicts bridge collapse. The first goal is to detect
repeatable deviations from a measured healthy baseline.

## 2. Natural Frequency

A structure tends to vibrate at certain preferred frequencies after it
is disturbed. These are called its **natural frequencies**.

A simple mass--spring system helps explain the relationship:

\[ f_n = `\frac{1}{2\pi}`{=tex}`\sqrt{\frac{k}{m}}`{=tex} \]

Where:

-   (f_n): natural frequency, measured in hertz (Hz).
-   (k): stiffness of the spring or structure.
-   (m): mass of the system.

For a simplified system, if mass stays constant:

-   Increasing stiffness generally increases natural frequency.
-   Decreasing stiffness generally decreases natural frequency.

For example, a stiffer spring carrying the same weight returns the
weight toward its equilibrium position more quickly, so it completes
more vibration cycles per second. A softer spring generally vibrates
more slowly.

A bridge is more complex than a single spring. Its measured natural
frequencies depend on its mass, stiffness, boundary conditions,
connections, and structural configuration.

**Important:** A loosened bolt may change local joint stiffness,
contact, friction, or damping. It may cause measurable changes in the
vibration response, but it does not guarantee a detectable shift in the
bridge's overall first natural frequency. This must be tested
experimentally.

## 3. Vibration Modes and Mode Shapes

A bridge can vibrate in several different patterns, called **vibration
modes**. Each mode has its own natural frequency and mode shape.

Examples include:

-   **Vertical bending:** the bridge deck bends up and down.
-   **Lateral bending:** the bridge moves from side to side.
-   **Torsion:** the bridge twists around its length.

A mode shape describes how different points on the structure move
relative to one another during a particular mode.

Sensor location matters because a sensor placed near a point with very
little movement for a particular mode may not capture that mode clearly.

For the scaled prototype, the team should begin with a primary
accelerometer near the mid-span, then test other locations such as
quarter-span points and near selected joints. The final placement should
be selected from measured results, not assumed in advance.

## 4. Time-Domain and Frequency-Domain Signals

An accelerometer records acceleration over time. This is called a
**time-domain signal**.

A time-domain recording can show when and how strongly the prototype
vibrates, but its frequency components are not always obvious by looking
at the raw waveform.

Signal processing can transform or analyze this recording in the
frequency domain to reveal which frequencies contribute to the
vibration.

Two useful tools are FFT and PSD.

## 5. Fast Fourier Transform (FFT)

The **Fast Fourier Transform (FFT)** is an efficient algorithm for
calculating the Discrete Fourier Transform. It converts a sampled signal
from the time domain into its frequency components.

In StrataTwin, FFT can help identify prominent frequency peaks in the
bridge's acceleration signal.

A simplified process is:

1.  Record acceleration samples at a known, stable sampling rate.
2.  Remove the mean or DC offset when appropriate.
3.  Apply a suitable window function, such as Hann, to reduce spectral
    leakage.
4.  Calculate the FFT.
5.  Convert FFT bins into frequency values.
6.  Inspect the spectrum and identify prominent peaks within the
    validated frequency range.

The frequency resolution of an FFT depends on the sampling rate and the
number of samples:

\[ `\Delta `{=tex}f = `\frac{f_s}{N}`{=tex} \]

Where:

-   (f_s): sampling rate in samples per second (Hz).
-   (N): number of samples in the analyzed window.
-   (`\Delta `{=tex}f): frequency spacing between adjacent FFT bins.

For example, a longer recording window gives finer frequency spacing,
provided the signal remains sufficiently stable during that window.

**Important:** The largest FFT peak is not automatically a bridge
natural frequency. It could be caused by the shaker, impact,
environmental vibration, electrical noise, or another source. The team
should validate candidate structural peaks using repeatable tests and,
where possible, measurements at more than one sensor location.

## 6. Power Spectral Density (PSD)

**Power Spectral Density (PSD)** describes how the signal's power or
mean-square content is distributed across frequency.

PSD is useful for comparing vibration energy across frequency bands and
comparing repeated recordings. It can make changes in spectral content
easier to observe, especially when signals contain noise.

A common method for estimating PSD is **Welch's method**:

1.  Divide the signal into overlapping segments.
2.  Apply a window to each segment.
3.  Calculate the periodogram for each segment.
4.  Average the periodograms.

Averaging reduces the variability of a single spectral estimate.

FFT and PSD are related but are not interchangeable:

-   FFT provides the frequency components of a particular sampled
    window.
-   PSD estimates how signal power is distributed over frequency,
    commonly using averaged segments.

For StrataTwin, FFT can be used to locate candidate peaks, while PSD can
support more stable comparisons between healthy and altered structural
conditions.

## 7. Dominant Frequency Extraction

A **dominant frequency** is a prominent frequency component in a
selected frequency range.

Proposed extraction procedure:

1.  Define the frequency range that the hardware and prototype can
    measure reliably.
2.  Calculate the FFT magnitude spectrum and/or PSD.
3.  Exclude the zero-frequency component and known irrelevant frequency
    regions where justified.
4.  Detect local peaks above a documented prominence threshold.
5.  Record each candidate peak's frequency and magnitude or PSD level.
6.  Repeat the test and check whether the peak appears consistently.
7.  Compare the candidate peaks across sensor locations and test
    conditions.

The team should not select a frequency range or peak threshold
arbitrarily. These values must be justified by the prototype's measured
behavior, sensor configuration, and excitation method.

## 8. Noise Sources and Filtering

Measurements may contain unwanted components from:

-   Accelerometer electronic noise and measurement limitations.
-   Loose sensor mounting or movement of the sensor itself.
-   Breadboard, jumper wires, or unstable electrical connections.
-   Vibrations from the table, floor, or surrounding environment.
-   Inconsistent impacts or excitation.
-   Wi-Fi or data-transfer implementation problems if acquisition and
    transmission are not separated properly.

Possible digital filters include:

  -----------------------------------------------------------------------
  Filter                  Purpose                 Use in this project
  ----------------------- ----------------------- -----------------------
  Low-pass                Reduces components      Useful when
                          above a selected cutoff high-frequency noise is
                          frequency               outside the structural
                                                  range of interest

  High-pass               Reduces DC offset and   May help remove slow
                          very slow drift         trends, while
                                                  preserving relevant
                                                  vibration frequencies

  Band-pass               Keeps a selected        Useful when the
                          frequency band          expected structural
                                                  frequency range has
                                                  been established
  -----------------------------------------------------------------------

Filter cutoffs must be chosen only after preliminary measurements. An
arbitrary filter may remove a real structural vibration mode.

Filtering should be applied consistently to healthy and test recordings.
The team should preserve raw recordings so results can be reprocessed if
the filter design changes.

## 9. Sampling Rate and Hardware Considerations

The proposed primary sensor is the **ADXL345**, connected to the
**ESP32-WROOM-32**, with SPI proposed as the interface. An MPU6050 is
proposed as an optional secondary sensor.

The hardware report lists an ADXL345 output data rate (ODR) up to 3200
Hz and a bandwidth figure up to 1600 Hz. These figures must be
interpreted carefully:

-   ODR is the rate at which the sensor produces output samples; it does
    not by itself guarantee accurate measurement of every frequency up
    to that rate.
-   The selected sensor bandwidth, output data rate, measurement range,
    noise, configuration, and actual data-transfer performance all
    affect usable measurements.
-   The Nyquist principle requires a sampling rate greater than twice
    the highest frequency of interest. In practice, suitable margin and
    anti-alias filtering are also needed.
-   The ADXL345's resolution depends on its measurement range. The
    commonly specified full-resolution mode provides up to 13-bit
    resolution at lower ranges (for example, ±2 g); it should not be
    described as 13-bit resolution at ±16 g without checking the exact
    operating mode and datasheet.
-   The MPU6050's 16-bit output resolution does not automatically mean
    it is more accurate or more suitable for this vibration measurement.

Before finalizing the acquisition configuration, the Hardware and Signal
Processing pairs must agree on:

-   Expected structural frequency range of the physical model.
-   Sensor measurement range and output data rate.
-   Sensor bandwidth and filtering configuration.
-   SPI/I2C interface and achievable stable sample rate.
-   Sampling duration and number of samples per test.
-   Sensor axis or axes to be recorded.
-   Sensor mounting method and exact position.
-   Whether acquisition can continue without gaps while data is
    transmitted.

**Recommended initial approach:** record and validate data locally or
buffer it before transmission. Do not assume that sending every sample
over Wi-Fi/MQTT will automatically preserve perfectly uniform sampling
intervals. Each sample or recording should have reliable timing
information.

The MPU6050 gyroscope measures angular velocity, from which orientation
changes can be estimated over time, but integration can drift. It does
not directly measure structural displacement. Accelerometer readings
also cannot distinguish gravity from dynamic acceleration in every
situation without appropriate processing. Therefore, the MPU6050 should
be treated as an optional complementary measurement, not as a guaranteed
direct detector of bolt loosening or foundation displacement.

## 10. Healthy Baseline Creation

A **healthy baseline** is a reference description of how the prototype
behaves when its structure and connections are in a known healthy
condition.

A single recording is not enough. Measurements should be repeated under
controlled and documented conditions.

### Proposed baseline procedure

1.  Assemble the prototype and inspect all connections.
2.  Fix the sensor firmly in a documented position and orientation.
3.  Keep the sensor, sampling configuration, excitation method, and test
    setup consistent.
4.  Record multiple healthy trials.
5.  Apply the same preprocessing, filtering, FFT, and PSD steps to every
    trial.
6.  Extract features such as:
    -   Candidate natural-frequency peaks.
    -   Peak magnitudes.
    -   PSD values or band power in selected frequency bands.
    -   RMS acceleration.
    -   Variability between repeated measurements.
7.  Calculate the mean and standard deviation of each selected feature
    across healthy trials.
8.  Store the raw recordings, extracted features, and test metadata.

For a later test, compare its features with the healthy distribution
rather than comparing against one exact frequency number.

A simple initial anomaly rule could flag a feature when it moves outside
a range established from healthy repeatability, for example a baseline
mean plus or minus a selected number of standard deviations. The
multiplier and thresholds must be chosen after collecting enough data
and evaluating false alarms; they should not be invented in advance.

## 11. How Structural Changes May Affect Vibration Signals

A structural change can affect one or more vibration characteristics:

-   Natural-frequency peak locations may shift.
-   Peak magnitudes may increase or decrease.
-   Damping may change, affecting how quickly vibration decays.
-   PSD energy may change in particular frequency bands.
-   The vibration response may become less repeatable or more nonlinear.

For example, loosening a bolt may alter the stiffness and contact
behavior of a joint. Depending on the structure and test conditions,
this may change the measured vibration response.

However:

-   A frequency shift alone does not identify the exact defect.
-   A small local defect may not noticeably change a global mode.
-   The direction and size of a measured change depend on the prototype,
    defect severity, sensor location, and excitation.
-   A sensor near a joint does not automatically prove that the joint's
    bolt is loose.

The team must create controlled test cases: healthy condition, then one
intentionally altered condition at a time, such as a bolt loosened by a
documented amount. Each condition should be measured repeatedly. This
makes it possible to determine whether the observed changes are
consistent and distinguishable from normal measurement variation.

## 12. Proposed Signal Analysis Workflow

The proposed initial workflow is:

``` text
ADXL345 Acceleration Samples
            |
            v
Timestamp / Sampling Validation
            |
            v
Raw Data Storage
            |
            v
Preprocessing
(DC removal, quality checks)
            |
            v
Digital Filtering
(only justified frequency range)
            |
            +----------------------+
            |                      |
            v                      v
           FFT                    PSD
            |                      |
            +----------+-----------+
                       |
                       v
             Feature Extraction
       (peak frequencies, magnitudes,
          band power, RMS, variability)
                       |
                       v
             Compare with Healthy
                   Baseline
                       |
                       v
          Normal / Potential Anomaly
                       |
                       v
          Send Result to Dashboard
```

This is a proposed research workflow. Implementation details and
thresholds will be selected after the hardware configuration and initial
experimental recordings are available.

## 13. Experimental Validation Plan

To verify that the proposed method works on the physical model:

1.  Record several trials with the prototype in a healthy condition.
2.  Repeat the same excitation and recording procedure for every trial.
3.  Create the healthy baseline from these recordings.
4.  Introduce one controlled structural change, such as loosening a
    selected bolt by a documented amount.
5.  Record several trials again without changing sensor position or
    acquisition settings.
6.  Compare frequency peaks, PSD features, RMS, and trial-to-trial
    variability.
7.  Repeat the experiment to check whether the result is consistent.
8.  If possible, test more than one sensor location to understand which
    modes and changes are observable.

Evaluation should consider:

-   Whether the altered condition produces a repeatable measurable
    change.
-   Whether healthy trials are incorrectly flagged (false positives).
-   Whether altered trials are detected (detection rate).
-   Whether results remain consistent across repeated tests.
-   Whether the system can identify sensor/data-quality failures.

The first prototype should report **Normal** or **Potential Anomaly**,
with the supporting measured feature changes. It should not claim to
predict collapse or identify a specific defect unless later experiments
provide sufficient evidence.

## 14. Coordination Required with the Hardware Pair

Before implementation, confirm the following with the Hardware pair:

-   Final primary sensor and exact module.
-   Whether the ADXL345 will be used in SPI mode.
-   Expected frequency range of the scaled bridge.
-   Actual configured ODR, bandwidth, and measurement range.
-   Stable sampling rate achieved in practice.
-   Sensor mounting and placement.
-   Recording duration and sample count per trial.
-   Excitation method (for example, a repeatable controlled impact or
    shaker).
-   How timestamps and missing samples will be handled.
-   Whether the MPU6050 is required in the first prototype or deferred.

The hardware recommendation remains provisional until these points are
tested.

## 15. Phase 0 Scope and Deliverables

This document completes the **research and proposed methodology** stage
for Signal Processing.

Phase 0 does not require a completed FFT implementation, trained AI
model, or validated defect classifier. Those activities should follow
after the hardware acquisition setup is working and reliable data has
been collected.

**Deliverable:** `docs/research/signal-processing-plan.md`

## 16. References

The following primary technical documentation should be consulted during
implementation:

1.  Analog Devices, **ADXL345 Data Sheet** --- output data rates,
    bandwidth, measurement ranges, resolution, noise, and SPI/I2C
    configuration.
    https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL345.pdf
2.  TDK InvenSense, **MPU-6000/MPU-6050 Product Specification** ---
    accelerometer and gyroscope specifications and configuration.
    https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Datasheet1.pdf
3.  Espressif, **ESP32 Series Datasheet** --- microcontroller and
    interface capabilities.
    https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf
4.  National Instruments, **Understanding FFTs and Windowing** ---
    introductory reference for frequency analysis and spectral leakage.
    https://www.ni.com/en/shop/data-acquisition/measurement-fundamentals/analog-fundamentals/understanding-ffts-and-windowing.html
5.  Welch, P. D. (1967), **The use of fast Fourier transform for the
    estimation of power spectra: A method based on time averaging over
    short, modified periodograms**, IEEE Transactions on Audio and
    Electroacoustics, 15(2), 70--73.

------------------------------------------------------------------------

**Research conclusion:** The recommended starting method is to collect
repeatable acceleration recordings using the ADXL345, validate the
actual sampling configuration, analyze the recordings using FFT and PSD,
extract stable vibration features, and compare those features against a
healthy baseline. Controlled experiments are required before claiming
that a particular structural defect can be detected reliably.
