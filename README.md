# StrataTwin Dashboard (Issue #12)

React + Three.js (React Three Fiber) digital twin dashboard: procedural truss bridge, sensor status, vibration charts, analysis results, alerts, and simulation vs physical data separation.

## Run

```bash
npm install
cp .env.example .env     # set VITE_API_BASE to Pair 4's backend
npm run dev              # http://localhost:5173
```

If the backend is unreachable (or `VITE_USE_MOCK=true`) the dashboard uses **placeholder data** from `src/mock.js` and the header shows "API unreachable · placeholder data". Placeholder sensor positions, frequencies and signals are invented and must not be treated as results.

## Structure

| File | Role |
|---|---|
| `src/api.js` | Only place that calls the REST API. Endpoint paths live in `paths`. |
| `src/mock.js` | Placeholder data used when the API is unavailable. |
| `src/Bridge3D.jsx` | Procedural truss bridge, sensor markers, optional region highlight (R3F). |
| `src/Panels.jsx` | Sessions, analysis, sensors, alerts, vibration chart, healthy-vs-changed table. |
| `src/App.jsx` | State, loading, polling (`VITE_POLL_MS`, default 5000 ms, only while the API is connected). |

## REST contract (ASSUMED, to be confirmed with Pair 4)

All GET, JSON. Base URL from `VITE_API_BASE` or the box in the header (saved in the browser).

| Endpoint | Response |
|---|---|
| `/sessions` | `[{ id, source: "simulation"\|"physical", condition: "healthy"\|"changed-stiffness", label, started }]` |
| `/sessions/:id/sensors` | `[{ id, position: [x,y,z], status: "online"\|"offline"\|"fault", statusDetail, sampleRateHz, lastSeen, region, regionEvidence }]` |
| `/sessions/:id/vibration?sensor=S1` | `{ sensorId, sampleRateHz, unit, samples: number[] \| null }` (`null` if the sensor is not online) |
| `/sessions/:id/analysis` | `{ state: "normal"\|"potential"\|"insufficient", channelsUsed, channelsTotal, dominantHz, baselineHz, shiftPct, reason, localization: { supported, region: { name, xRange }, note } }` |
| `/sessions/:id/alerts` | `[{ id, kind: "structural"\|"sensor", severity, title, detail, time }]` |

If Pair 4's shapes differ, adapt them in `src/api.js` (map to the shapes above) so components stay unchanged. The bridge coordinates assume length 16 along x (-8..8), height 2, width ±1.2; sensor positions from Pair 1 and 3 must use the same frame.

## Display rules (acceptance criteria)

- **Simulation vs physical:** every session shows a Simulation (dashed amber, hatched) or Physical (solid steel) badge; the 3D view, chart card and banner follow the session's `source`. Healthy-vs-changed comparison and baseline overlay only use sessions from the same source.
- **Analysis states:** Normal, Potential Anomaly, Insufficient Data.
- **Sensor faults are not structural anomalies:** sensor `offline`/`fault` use a separate purple style, a "Sensor" alert tag, and a "Sensor health" row. A sensor with no signal shows "No valid signal", never a structural result.
- **No unsupported localization:** a region is highlighted only when `analysis.state` is `potential`, `localization.supported` is true, a region with `xRange` is provided, and at least one sensor has `regionEvidence: true` and a `region`. Otherwise the panel states that defect location is not shown.

## Phase 1B checklist (needs backend and hardware)

- [ ] Point `VITE_API_BASE` at Pair 4's backend; enable CORS for the dev origin.
- [ ] Replace placeholder sensor positions with Pair 1/3 locations.
- [ ] Confirm analysis fields and the Insufficient Data rule with Pair 2.
- [ ] Verify real sensor `status` reflects actual device connectivity (unplug a device; it must turn offline without changing the structural state).
- [ ] Physical session history lists real sessions; Healthy and Changed-Stiffness sessions compare correctly.
- [ ] Polling updates sensors, alerts and charts without a reload.
- [ ] Integration test with Pair 4: record results here.

## Status / known limitations

- The project was written without being able to run `npm install` or a build in the authoring environment. Run `npm run build` first and fix any dependency-version issues.
- Phase 1B items above are not done: they require the backend and physical data.
