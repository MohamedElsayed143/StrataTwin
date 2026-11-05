# StrataTwin — Phase 0 Final Report
## Research Review, Approved Technical Decisions, and Phase 1 Baseline

**Project:** StrataTwin — Digital Twin for Bridge Structural Health Monitoring  
**Document:** Phase 0 Final Report  
**Version:** 1.0  
**Date:** 4 November 2026  
**Status:** Approved technical baseline for Phase 1

---

## 1. Executive Summary

Phase 0 investigated the main technical components required to build StrataTwin: the physical bridge prototype, sensors and microcontroller, signal processing, simulation, backend and data architecture, and 3D dashboard.

Based on the research review, the team has approved a unified technical direction for Phase 1.

StrataTwin aims to monitor vibration behavior in a scaled bridge prototype, analyze changes against a healthy baseline, and present the results through an interactive digital-twin dashboard.

**Project scope:** The initial system is intended to demonstrate the detection of abnormal vibration behavior in the tested scaled prototype. It is not a certified structural-health assessment system and must not be presented as capable of predicting the collapse of real-world bridges.

---

## 2. Phase 0 Deliverables Review

| Workstream | Phase 0 research output | Conclusion |
|---|---|---|
| Hardware Research | Comparison of ESP32 boards, vibration sensors, and initial sensor-placement options | ESP32-WROOM-32 and ADXL345 selected as the initial hardware direction |
| Signal Processing Research | Natural frequency, vibration modes, FFT, PSD, filtering, healthy baseline, and anomaly-analysis workflow | Python-based signal-processing pipeline selected |
| Simulation Research | Research into synthetic vibration-signal generation and bridge-model approaches | Python, NumPy, and SciPy selected for the initial simulation engine |
| Data Architecture | Proposed MQTT/REST communication, backend flow, and database entities | MQTT, REST API, FastAPI, and PostgreSQL selected |
| Dashboard Design | Comparison of 3D engines and proposed dashboard layout | React, Three.js, and React Three Fiber selected |

### 2.1 Key Findings

1. The accelerometer measures acceleration over time; natural frequencies and vibration characteristics must be estimated through signal analysis.
2. FFT and PSD can help identify frequency-domain characteristics, but spectral peaks must be interpreted and validated rather than automatically assumed to be structural modes.
3. A healthy baseline must be collected through repeated tests under controlled and documented conditions.
4. A change in stiffness may affect vibration behavior, but it is not guaranteed to produce a clearly measurable change in every sensor or in the first natural frequency.
5. Synthetic simulation is useful for developing and testing software before physical data is available. It is not equivalent to a validated finite-element structural simulation.
6. High-frequency vibration samples should be transmitted in batches rather than as one MQTT message or database record per sample.
7. The system must distinguish structural-anomaly indications from sensor faults, missing data, and offline devices.

---

## 3. Approved Technical Decisions

The following decisions are approved as the shared technical baseline for Phase 1.

| # | Area | Approved decision |
|---:|---|---|
| 1 | Bridge Structure | Truss Bridge |
| 2 | Bridge Material | Test MDF and acrylic at sample/joint level before selecting the final construction material |
| 3 | Primary Sensor | ADXL345 three-axis accelerometer |
| 4 | Secondary Sensor | MPU6050 is optional and is not required for the first iteration |
| 5 | Microcontroller | ESP32-WROOM-32 |
| 6 | Initial Sensor Count | Start with one sensor, then expand to two after acquisition validation |
| 7 | Initial Sensor Position | Mid-span for the first sensor |
| 8 | Signal-Processing Location | Python backend |
| 9 | Simulation Technology | Python, NumPy, and SciPy |
| 10 | Telemetry Protocol | MQTT |
| 11 | Management/API Protocol | REST API |
| 12 | Vibration Data Format | Batch-based telemetry using a centrally defined data contract |
| 13 | Backend Framework | FastAPI |
| 14 | Initial Database | PostgreSQL |
| 15 | Signal-Processing Pipeline | Preprocessing, justified filtering, FFT/PSD, feature extraction, and baseline comparison |
| 16 | Initial Anomaly Method | Statistical/rule-based assessment; machine learning is deferred |
| 17 | 3D Engine | Three.js with React Three Fiber |
| 18 | Initial 3D Model | Simple procedural bridge model; Blender assets may be introduced later if needed |
| 19 | Dashboard | 3D bridge, sensor markers, charts, device status, analysis results, and alerts |
| 20 | Team Workflow | Five pairs working in parallel workstreams with central integration |
| 21 | Code Workflow | Feature branches and pull requests into `develop`; leader-controlled integration; `main` remains stable |
| 22 | Project Tracking | GitHub Issues and GitHub Project Board |
| 23 | Integration Strategy | Simulation and physical hardware use the same logical data contract and analysis pipeline, with the source clearly identified |

---

## 4. Approved System Architecture

### 4.1 High-Level Architecture

```text
PHYSICAL INPUT                                  SIMULATED INPUT
Bridge Prototype                                Python Simulation
      |                                               |
ESP32-WROOM-32                                  NumPy / SciPy
      |                                               |
ADXL345 Accelerometer                           Synthetic Vibration
      |                                               |
      +-------------------+---------------------------+
                          |
                 Common Data Contract
                          |
             MQTT (physical telemetry)
             REST/API adapter (simulation input)
                          |
                    FastAPI Backend
                          |
             Validation and Data Management
                          |
                  PostgreSQL Database
                          |
                Signal-Processing Layer
          Preprocessing / FFT / PSD / Features
             Healthy Baseline / Assessment
                          |
                 Analysis Results / Alerts
                          |
              React + Three.js Dashboard
                          |
            3D Bridge / Sensors / Charts / Alerts
```

**Integration note:** Simulation does not have to publish through the physical ESP32/MQTT route in the first version. It can submit data through a backend adapter or API while preserving the same data contract. The system must label the source as `simulation` or `physical`.

### 4.2 Physical Data Flow

1. ADXL345 measures acceleration along its axes.
2. ESP32 collects samples using a validated acquisition configuration.
3. ESP32 groups samples into batches.
4. Batches are transmitted through MQTT.
5. FastAPI validates and stores incoming data.
6. The signal-processing service analyzes the data.
7. Results and alerts are stored.
8. The dashboard retrieves and visualizes the results.

### 4.3 Simulation Data Flow

1. The user selects a simulation scenario.
2. The simulation engine generates a synthetic vibration signal.
3. The generated data is packaged using the agreed data contract.
4. The backend accepts it through the simulation input route.
5. The same analysis pipeline processes the signal.
6. The dashboard displays the result with a clear simulation label.

---

## 5. Hardware Decisions and Phase 1 Validation

### 5.1 Selected Components

- **ESP32-WROOM-32:** primary microcontroller and connectivity device.
- **ADXL345:** primary three-axis accelerometer for vibration acquisition.
- **MPU6050:** optional future sensor if a specific tilt/rotation measurement requirement is established.
- **SW-420:** excluded from the primary design because its simple digital vibration indication does not provide the continuous acceleration signal required for the planned analysis.

### 5.2 Sensor Interface and Mounting

The initial hardware recommendation is to connect the ADXL345 to the ESP32 using SPI. The hardware pair must verify the actual module pinout, voltage compatibility, wiring, and stable acquisition before freezing the implementation.

The first sensor will be placed at the bridge mid-span. A second sensor location will be selected after prototype and placement tests.

### 5.3 Parameters Requiring Experimental Validation

The following values must not be assumed from a component's advertised maximum specifications:

- Actual sampling rate achieved by the sensor and ESP32 together.
- Sensor output data rate and usable measurement bandwidth.
- Acquisition duration and batch size.
- Sensor mounting method and orientation.
- Timestamp accuracy and sample-interval consistency.
- Data loss, buffering, and recovery behavior.
- Repeatability of measurements under the same test conditions.

The ADXL345's advertised output data rate must not be treated as proof that the complete sensor-and-microcontroller system can deliver equally useful measurement bandwidth.

---

## 6. Signal-Processing Plan

### 6.1 Agreed Pipeline

```text
Raw Acceleration Samples
          |
Data Validation
          |
Preprocessing
(detrending / segmentation / windowing as appropriate)
          |
Filtering
(only after the frequency range and noise sources are understood)
          |
FFT and PSD
          |
Feature Extraction
(dominant peaks / RMS / selected band powers)
          |
Healthy Baseline Comparison
          |
Statistical Anomaly Assessment
          |
Normal / Potential Anomaly / Insufficient Data
```

### 6.2 Key Principles

- Preserve the raw acquired signal; do not make filtered data the only stored copy.
- Select the sampling rate based on the frequency range of interest and the sensor's actual usable bandwidth.
- Respect the Nyquist requirement and consider an appropriate margin and anti-aliasing.
- FFT peaks may represent structural response, excitation, harmonics, or noise; interpretation requires repeatable tests.
- PSD, including Welch's method where appropriate, can provide a more stable estimate of signal-power distribution.
- Establish the healthy baseline using repeated measurements under controlled conditions.
- Compare equivalent sensor positions, orientations, acquisition settings, and excitation conditions.
- Begin with statistical or rule-based anomaly assessment. Machine learning is deferred until sufficient representative and labelled data exists.

### 6.3 Initial Features to Investigate

- Dominant frequency peaks.
- Peak amplitude.
- RMS acceleration.
- Selected frequency-band power.
- Repeatability and variability across repeated healthy tests.

The exact feature set and thresholds will be finalized using experimental data during Phase 1.

---

## 7. Simulation Plan

The first simulation engine will use:

- Python
- NumPy
- SciPy

### 7.1 Initial Scenarios

1. Healthy reference signal.
2. Changed-stiffness scenario.
3. Added measurement noise.
4. Different excitation conditions.

The simulation must provide data in a format compatible with the physical-data analysis pipeline.

**Scope limitation:** The initial simulation is a mathematical synthetic-signal generator. It is not a finite-element analysis model and must not be described as a physically validated structural simulation. Calibration against physical prototype measurements is a later objective.

---

## 8. Backend, Communication, and Data Architecture

### 8.1 Approved Technologies

- Backend: FastAPI.
- Database: PostgreSQL.
- Physical telemetry: MQTT.
- Device management and application queries: REST API.
- Simulation ingestion: backend adapter/API using the same logical data contract.

### 8.2 Data Contract Requirements

Vibration data must be transmitted in batches. Each batch should include, at minimum:

- `device_id`
- `sensor_id`
- `session_id`
- `sequence`
- `sampling_rate_hz`
- `sample_count`
- `start_timestamp`
- measurement unit
- axis sample arrays
- source identifier (`physical` or `simulation`)
- acquisition/configuration metadata where required

The final schema must define timestamp units, sample timing, axis conventions, units, validation rules, and duplicate handling.

MQTT QoS 1 can result in duplicate delivery. The backend must use identifiers such as session and sequence number to detect and handle duplicate batches.

### 8.3 Initial Database Entities

- Devices
- Sensors
- Test Sessions
- Vibration Batches
- Analysis Results
- Alerts

The first version will use PostgreSQL. A separate time-series database is not required unless later measurements demonstrate a concrete performance need.

---

## 9. Dashboard and Digital Twin

### 9.1 Approved Technologies

- React
- Three.js
- React Three Fiber

### 9.2 Initial Dashboard Capabilities

- Display the bridge model in 3D.
- Show sensor locations and sensor/device status.
- Display vibration charts and analysis results.
- Show alerts and their current status.
- Distinguish physical data from simulated data.
- Display the relevant bridge region only where a defensible sensor-to-region mapping exists.

### 9.3 Status Interpretation

| State | Meaning |
|---|---|
| Normal | Available measurements are within validated baseline limits |
| Potential Anomaly | Measurements differ from the baseline enough to require review |
| High Deviation | A configured high-deviation rule has been met; this is not a claim of imminent collapse |
| Sensor Offline/Fault | The device or sensor is unavailable or its data is invalid |

A sensor fault or missing data must never be presented as a structural anomaly.

The dashboard's red/yellow/green visual treatment is a user-interface representation of the system's assessment, not a certified structural-safety rating.

---

## 10. Phase 1 Workstreams

The team will be organized into five pairs.

| Pair | Workstream | Main responsibility |
|---|---|---|
| Pair 1 | Hardware | Bridge prototype, sensors, ESP32 firmware, real data acquisition |
| Pair 2 | Signal Processing | Preprocessing, FFT/PSD, features, baseline, anomaly assessment |
| Pair 3 | Simulation | Synthetic vibration-signal generation and test scenarios |
| Pair 4 | Backend | FastAPI, MQTT ingestion, PostgreSQL, data validation, APIs |
| Pair 5 | Digital Twin / UI | React dashboard, 3D bridge, sensor mapping, charts, alerts |

### 10.1 Hardware Pair — Phase 1 Scope

The Hardware pair is responsible for producing a working physical acquisition setup and validated real vibration data. Its role is not limited to purchasing components or assembling the bridge.

#### H1 — Bridge Design and Construction

- Produce a practical Truss Bridge drawing with dimensions and member/joint details.
- Evaluate MDF and acrylic using small material/joint tests before selecting the final material.
- Build the scaled bridge prototype.
- Document dimensions, support conditions, construction method, and limitations.

**Deliverables:** bridge drawing, material-test notes, prototype photos, and construction documentation.

#### H2 — Sensor and Microcontroller Setup

- Prepare the ESP32-WROOM-32.
- Connect and configure the ADXL345 using the approved initial interface (SPI).
- Verify module pinout, voltage compatibility, and stable wiring.
- Mount the sensor firmly and document its position and orientation.
- Start with one sensor; add a second only after the first acquisition setup is validated.

**Deliverables:** wiring diagram, component configuration, sensor-mounting documentation, and working hardware setup.

#### H3 — Firmware and Data Acquisition

- Implement three-axis acceleration acquisition.
- Measure and validate the achievable sampling rate.
- Capture sample counts and timing information.
- Detect missing, duplicated, or irregular samples where possible.
- Keep acquisition configuration explicit and reproducible.

**Deliverables:** ESP32 firmware, acquisition configuration, sample test logs, and raw sample export.

#### H4 — Repeatable Excitation and Test Procedure

- Define a safe and repeatable method to excite the bridge, such as controlled displacement and release or another repeatable mechanical method.
- Document the test procedure and conditions.
- Define how the healthy condition is recorded.
- Define a controlled and repeatable changed-stiffness test, subject to prototype design and safe testing.

**Deliverables:** test protocol, healthy-test recordings, changed-stiffness recordings, and test-condition log.

#### H5 — MQTT and Batch Transmission

- Connect the ESP32 to Wi-Fi and the agreed MQTT broker.
- Package samples according to the centrally approved batch data contract.
- Implement sequence numbering and basic retry/buffering behavior.
- Test connection loss and recovery.
- Do not send every accelerometer sample as an individual MQTT message.

**Deliverables:** MQTT publishing firmware, sample batch payloads, and connection/recovery test results.

#### H6 — Data Validation and Handover

- Provide repeatable real sensor datasets.
- Document sampling rate, sensor settings, orientation, mounting, and test procedure.
- Work with Signal Processing to confirm that the recorded data can be analyzed.
- Work with Backend to confirm that the batch payload is accepted and stored.
- Report limitations, measurement noise, and acquisition problems.

**Deliverables:** real vibration dataset, hardware/firmware documentation, validation report, and handover instructions.

### 10.2 Hardware Acceptance Criteria

The Hardware workstream is ready for integration when:

1. The bridge prototype is assembled and documented.
2. The ESP32 reads valid three-axis ADXL345 data.
3. The achieved sampling rate and sensor configuration are measured and documented.
4. Repeated tests under the same conditions produce usable, reasonably repeatable recordings.
5. The team can record both a healthy case and at least one controlled changed-stiffness case, if the prototype safely permits it.
6. Data batches conform to the agreed contract and can be received by the backend.
7. The Signal Processing pair confirms that the exported data is usable for the planned analysis.

---

## 11. Team Structure and Integration Responsibilities

### 11.1 Five-Pair Structure

| Pair | Workstream | Main responsibility |
|---|---|---|
| Pair 1 | Hardware | Physical prototype and real data acquisition |
| Pair 2 | Signal Processing | Vibration analysis and anomaly assessment |
| Pair 3 | Simulation | Synthetic signal generation |
| Pair 4 | Backend | Data ingestion, storage, and APIs |
| Pair 5 | Digital Twin / UI | Dashboard and 3D visualization |

### 11.2 Integration Rules

- All pairs must follow the approved architecture and shared data contract.
- No pair may independently change a shared protocol, schema, or major technology decision.
- Proposed changes must be raised as GitHub Issues or documented decision requests.
- Feature work must be performed on feature branches and submitted through pull requests to `develop`.
- Peer review is required.
- The project leader controls final integration into `develop`.
- `main` remains the stable branch.
- Integration must be tested across workstreams, not only within individual pairs.

---

## 12. Phase 1 Objectives

**Phase 1 Title: System Foundation & First Working Prototype**

The goal is to produce the first end-to-end demonstration while validating the physical acquisition path.

### 12.1 Expected Outcomes

1. A documented and constructed scaled Truss Bridge prototype.
2. A working ESP32 + ADXL345 acquisition setup.
3. A repeatable method for collecting healthy and changed-stiffness test data.
4. A Python synthetic-signal simulation engine.
5. A shared signal-processing pipeline for simulation and physical data.
6. A FastAPI backend with MQTT ingestion and PostgreSQL storage.
7. A first React + Three.js dashboard.
8. An end-to-end demo in which a selected simulation scenario produces an analyzed result visible on the dashboard.
9. A separate physical-data demonstration showing real acquisition and progress toward validating the same analysis pipeline.

### 12.2 Suggested First End-to-End Demo

1. Select a healthy or changed-stiffness simulation scenario.
2. Generate synthetic vibration data.
3. Submit it using the shared data contract.
4. Process it through the common analysis pipeline.
5. Store the data and analysis result.
6. Display charts and the assessment in the dashboard.
7. Show the relevant sensor/bridge region only to the extent supported by the prototype's sensor mapping.

In parallel, the Hardware pair demonstrates real sensor acquisition from the physical bridge model.

---

## 13. Deferred Decisions and Experimental Questions

These items are intentionally not frozen by Phase 0 because they require measurements or implementation evidence.

| Item | Why deferred | Required Phase 1 evidence |
|---|---|---|
| Final bridge material | Joint strength, cracking, and repeatability need physical tests | Material/joint test results |
| Final bridge dimensions | Must balance buildability and useful vibration behavior | Prototype drawing and initial tests |
| Final sampling rate | Depends on target frequency range and actual sensor/ESP32 performance | Measured acquisition test |
| Final batch size | Depends on sample rate, network behavior, and backend limits | End-to-end throughput test |
| Final number and locations of sensors | Coverage and usefulness must be tested | Sensor-placement comparison |
| MPU6050 inclusion | No confirmed initial requirement | Demonstrated need for gyro/tilt data |
| Filter parameters | Must be selected from observed signal/noise characteristics | Raw-signal and filter comparison |
| Baseline thresholds | Require repeated healthy measurements | Baseline statistics and validation |
| High-deviation thresholds | Require controlled tests and engineering interpretation | Test results and documented rationale |
| Machine learning | Requires representative labelled data | Dataset assessment before any ML decision |
| Separate time-series database | Not justified until a performance need is demonstrated | Database performance measurements |
| Advanced 3D assets | Not necessary for the first working model | MVP feedback and visualization needs |

---

## 14. Risks and Engineering Safeguards

1. **Overclaiming structural safety:** The system demonstrates anomaly indications on a scaled prototype; it is not a certified bridge-safety or collapse-prediction product.
2. **Uncontrolled tests:** Healthy and changed-stiffness recordings must use documented, repeatable test conditions.
3. **Incorrect sampling assumptions:** Sensor output data rate is not automatically the same as validated end-to-end sampling performance or usable bandwidth.
4. **Poor sensor mounting:** Loose mounting can dominate or distort the measured vibration response.
5. **Data duplication:** MQTT QoS 1 may deliver duplicates; batch identifiers and deduplication are required.
6. **Simulation/physical confusion:** Every dataset and result must identify its source.
7. **False localization:** A sensor does not automatically identify the exact location of arbitrary damage. The display must reflect only validated sensor-to-region relationships.
8. **Sensor faults misread as damage:** Offline, invalid, and missing-data states must be handled separately from structural-anomaly assessment.

---

## 15. Final Phase 0 Conclusion

Phase 0 has completed its research purpose and established an approved technical direction for StrataTwin.

The project will proceed with:

- A scaled Truss Bridge prototype.
- ESP32-WROOM-32 and ADXL345 for initial physical vibration acquisition.
- Python-based simulation and signal processing.
- MQTT batch telemetry and REST APIs.
- FastAPI and PostgreSQL.
- A shared data contract for simulated and physical data.
- React, Three.js, and React Three Fiber for the dashboard.
- Statistical baseline-based anomaly assessment as the initial detection approach.

Phase 1 will turn these decisions into a working prototype and validate the parameters that cannot be settled through research alone.

### Governance

The project leader owns approval of architecture-level changes. Teams may recommend changes with supporting evidence, but shared technology, data-contract, and integration decisions must be reviewed and recorded before implementation changes are made.
