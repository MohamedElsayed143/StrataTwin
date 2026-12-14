# Frontend API Contract

The frontend uses REST paths through `src/api.js`.

| Operation | Path |
|---|---|
| Sessions | `GET /api/sessions` |
| Sensors | `GET /api/sessions/{session_id}/sensors` |
| Vibration | `GET /api/sessions/{session_id}/vibration?sensor={sensor_id}` |
| Analysis | `GET /api/sessions/{session_id}/analysis` |
| Alerts | `GET /api/sessions/{session_id}/alerts` |

`VITE_API_BASE` supplies the base. The frontend accepts a session array or a
legacy `{ data: [...] }` envelope, but live/mock mixing is not permitted.

## Canonical source values

- `simulation`
- `physical`
- Missing or unknown values are rendered as `Unknown / Unclassified`.

Physical and simulation sessions must remain separated during charts,
baselines, comparisons, and 3D analysis display.

## Telemetry display rules

- `sampleRateHz` may represent a configured target or a measured rate. Components
  use `sampleRateKind: "target"` to label configured targets.
- `unit` must come from the backend. If missing, the UI shows `unit unknown`.
- Uptime timestamps must not be interpreted as UTC timestamps.
- Null, missing, and non-finite samples remain missing; charting must not draw
  a value for them.
- Batch identity and source metadata should remain attached to API records.
- A missing physical baseline must be shown as unavailable, not synthetic.

## Integration dependencies

Backend and Signal Processing source implementations are not present in the
frontend worktree. Exact live response schemas, real-time transport, sensor
position metadata, and callable processing results require cross-team
confirmation.
