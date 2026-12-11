# StrataTwin

StrataTwin is a digital twin prototype for a scaled bridge structure using
ESP32-WROOM-32, ADXL345 sensing, MQTT telemetry, a FastAPI/PostgreSQL backend,
Python signal processing, and a React/Three.js dashboard.

## Project status

The Frontend, Backend, Signal Processing, Hardware, and Simulation workstreams
are integrated on `develop`. Physical calibration, firmware compilation, live
MQTT delivery, database deployment, and end-to-end hardware validation remain
evidence-dependent.

## Components

- `src/` - React dashboard and React Three Fiber bridge model.
- `backend/` - FastAPI, SQLAlchemy, Alembic, MQTT ingestion, and REST APIs.
- `signal_processing/` - FFT/PSD, features, baselines, and callable processing.
- `Firmware/` - ESP32 and ADXL345 firmware.
- `simulation/` - reduced-order bridge simulation and synthetic datasets.
- `Docs/` - architecture, contracts, reports, and workstream documentation.

Simulation data is synthetic and must not be presented as physical
ADXL345 measurements or validated physical damage evidence.

## Frontend setup

```bash
cd StrataTwin
npm ci
cp .env.example .env.local
npm run dev
```

Set `VITE_API_BASE` to the deployment/backend base URL and leave
`VITE_USE_MOCK=false` for live operation.

## Simulation setup

```bash
cd simulation
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-dev.txt
.\\.venv\\Scripts\\python.exe -m pytest -q
```

## Verification

```bash
npm test
npm run build
python -m pytest -q backend/tests
cd signal_processing && python -m pytest -q
```

Hardware and simulation setup details are in their component folders.
