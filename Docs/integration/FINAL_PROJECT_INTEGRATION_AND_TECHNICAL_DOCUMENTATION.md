# Final StrataTwin Project Integration and Technical Documentation

## A. Executive summary

StrataTwin is an experimental digital twin prototype for monitoring a scaled
bridge using ESP32-WROOM-32, ADXL345 vibration sensing, MQTT, FastAPI,
PostgreSQL, Python signal processing, React, and React Three Fiber.

All four approved workstream branches were merged into `develop`. The frontend,
backend, callable signal-processing interface, hardware branch, and simulation
branch are now present in one repository. The implementation is verified by
component tests and builds, but it is not a full live end-to-end or physical
hardware validation.

The project does not claim collapse prediction, certified structural safety,
or validated real-world damage localization.

## B. Original architecture

```mermaid
flowchart LR
    H[ESP32 + ADXL345 / Virtual Generator] -->|MQTT batches| B[FastAPI Backend]
    S[Python Bridge Simulation] -->|Synthetic batches| B
    B -->|Stored telemetry| SP[Python Signal Processing]
    SP -->|Analysis result / insufficiency| B
    B -->|REST session, sensor, analysis, alert APIs| F[React Three.js Frontend]
```

## C. Workstream history

### Frontend

The original React/Vite dashboard was a mock-backed single-page UI. Integration
remediation added explicit mock mode, no live-to-mock fallback, source
normalization, unknown state handling, stale/API status, request cancellation,
safe chart inputs, and contract tests.

### Backend

The final Backend uses FastAPI, SQLAlchemy/Alembic, Pydantic, MQTT ingestion,
batch persistence, session/sensor REST routes, and an analysis/alert API. The
strict batch DTO now preserves approved telemetry metadata and rejects unknown
fields.

### Signal Processing

The callable interface provides FFT/PSD, features, source/axis metadata,
uniform-rate checks, batch aggregation, and baseline status. It does not claim
analysis against a physical baseline unless source-matched validated baseline
data is supplied. A 5-reading batch remains insufficient.

### Hardware

The firmware supports virtual and opt-in physical ADXL345 SPI acquisition,
MQTT publishing, boot identity, source/sensor identity, units, axis
orientation, timestamps, effective timing, and dropped-sample accounting.
Physical mode and publisher delivery remain unverified.

### Simulation

The simulation generates reduced-order bridge responses, configurations,
synthetic CSV/JSONL batches, figures, sensitivity data, and tests. It is not a
physical measurement or validated finite-element damage model.

## D. Final technical decisions

- Stack: React/Vite, Three.js/R3F, FastAPI, SQLAlchemy/PostgreSQL, Paho MQTT,
  Python/NumPy/SciPy.
- Canonical source values: `simulation`, `physical`, or unknown/unclassified.
- Sensor identities: `ADXL345` physical and `ADXL345_Mock` virtual.
- Physical orientation: `unknown` until validated.
- Canonical missed-sample field: `dropped_samples`.
- `sampling_rate_hz`: configured/advertised target.
- `effective_sampling_rate_hz`: effective timing only when supplied.
- Physical `UNCLASSIFIED` bridge state is not healthy.
- Strict Pydantic validation uses `extra="forbid"`.
- A source-matched physical baseline is required before physical anomaly
  classification.

See [FINAL_TELEMETRY_CONTRACT.md](FINAL_TELEMETRY_CONTRACT.md).

## E. Final data flow

1. The ESP32 virtual or physical sensor creates a telemetry batch.
2. MQTT sends the batch to the configured topic.
3. FastAPI validates, resolves source, deduplicates, and stores the batch.
4. Signal Processing validates samples/timing and returns available features
   or an insufficient/invalid/unclassified result.
5. Analysis and alerts are persisted or exposed by REST.
6. React requests sessions/sensors/vibration/analysis/alerts and distinguishes
   mock, live, simulation, physical, and unknown states.

## F. Repository structure

- `src/` - Frontend dashboard.
- `backend/` - FastAPI, migrations, models, MQTT, tests.
- `signal_processing/` - pipeline, interface, synthetic tests.
- `Firmware/` - ESP32 firmware and configuration example.
- `Data/` - Hardware offline validation data/checks.
- `simulation/` - simulation package, configs, datasets, tests.
- `Docs/` - architecture and integration documentation.

## G. Installation and execution

Frontend:

```bash
npm ci
cp .env.example .env.local
npm run dev
npm test
npm run build
```

Backend:

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest -q backend/tests
```

Signal Processing:

```bash
cd signal_processing
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Simulation:

```bash
cd simulation
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Live PostgreSQL, MQTT broker, and firmware setup are documented but were not
verified in this environment.

## H. Testing and verification

See [FINAL_INTEGRATION_EXECUTION_REPORT.md](FINAL_INTEGRATION_EXECUTION_REPORT.md).

## I. Security and repository hygiene

- `backend/.env` is ignored and remains a local credential-bearing file.
- `.env.example` contains placeholders only.
- Dependency audit reports a critical `cross-spawn` advisory.
- The build reports a bundle-size warning.
- Generated `dist/` and `node_modules/` are excluded from source commits.
- No credential, private broker URL, or database password was copied into docs.

## J. Known limitations

- No firmware compiler, Wokwi, or live MQTT broker test was executed.
- No physical board/ADXL345/bridge measurements exist.
- No live PostgreSQL/MQTT/Backend end-to-end test exists.
- No validated physical healthy baseline exists.
- No evidence-backed physical localization is implemented.
- Authentication and production security controls remain to be decided.
- Statistical thresholds are not physically calibrated.

## K. Final integration history

Actual merge commits and implementation commits are listed in
[FINAL_INTEGRATION_EXECUTION_REPORT.md](FINAL_INTEGRATION_EXECUTION_REPORT.md).
