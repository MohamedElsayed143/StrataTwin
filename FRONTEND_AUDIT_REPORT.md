# StrataTwin Frontend Audit Report

## Repository state

- Workspace: `C:\Users\Ahmed Elkhadry\Desktop\StrataTwin`
- Git status/HEAD could not be verified because this workspace is not a Git worktree.
- Frontend implementation: `StrataTwin/src`
- Stack: React 18, Vite 5, Three.js, React Three Fiber, React Drei.
- Scripts: `dev`, `build`, `preview`, and added `test`.
- Lockfile: `package-lock.json` is present.
- Backend/Signal Processing source files are absent from this worktree; only documentation, reports, generated caches, and compiled Python artifacts are visible.

## Prioritized issues

### Critical

1. Live API responses could silently fall back to mock data, mixing placeholder and real state.
2. The frontend did not handle unknown/missing source values safely.
3. A missing or malformed session response could leave the app in an indefinite loading state.
4. The actual Backend and callable Signal Processing implementations could not be verified locally.

### High

1. API reachability was represented by shared mutable state and concurrent requests.
2. Polling stopped after one failure and did not implement an explicit stale/retry state.
3. Chart inputs assumed valid arrays and rates, with unsafe zero/one-length and large-array behavior.
4. Sensor rates were presented without distinguishing measured rates from configured targets.
5. Mock `physical` sessions could be mistaken for measured bridge data outside explicit mock mode.

### Medium

1. No focused frontend contract tests.
2. No `.env.example` for frontend configuration.
3. Bundle splitting is not configured; the production bundle emits a 500 kB warning.
4. 3D sensor selection and list/table semantics need broader accessibility testing.
5. Existing documentation reports an assumed API contract and an unavailable Backend/Signal Processing source.

### Low

1. No dark-mode/contrast visual validation evidence.
2. No existing lint script or test framework for JSX components.

## Architecture findings

- The UI preserves React, Three.js, React Three Fiber, and the existing dashboard layout.
- A centralized REST helper and mock route are used.
- Sessions, sensors, analysis, alerts, charts, and 3D bridge state are locally/stateful in `App.jsx`.
- No WebSocket or SSE implementation exists; REST polling is the established mechanism.
- The backend contract reports session-scoped REST routes, but live source files are not available for runtime verification.
- Existing Signal Processing is offline CSV/JSON work rather than a callable batch API adapter.

## Security findings

- A backend environment file exists in the worktree and contains deployment configuration plus database credentials. It must not be committed or shared; rotate any credential that is already exposed.
- The frontend does not contain authentication token handling.
- API base URL is configurable through environment/local storage.
- `npm audit` found a critical transitive `cross-spawn` advisory and moderate `esbuild` advisory. The available non-breaking fix did not resolve the critical advisory; forcing Vite 8 for this fix would be a breaking framework upgrade and was not applied.

## Integration readiness

Not Hardware-Ready and not End-to-End Ready. Live API, processing, baseline, MQTT, and physical hardware behavior require reproducible cross-team evidence.
