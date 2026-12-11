# StrataTwin Frontend Remediation Report

## Implemented changes

- Removed automatic mock fallback from real API failures. Mock data now requires `VITE_USE_MOCK=true` and is labeled as development-only.
- Added `ApiError` categories for HTTP, JSON contract, and network failures.
- Normalized legacy `{ data: [...] }` session envelopes and direct session arrays.
- Added canonical source normalization: `simulation`, `physical`, or `unknown`.
- Updated the source pill and bridge banner to display unknown/unclassified data truthfully.
- Added mock-mode disclosure to the header and bridge banner.
- Added missing-baseline disclosure for healthy baseline comparison.
- Stopped unknown/malformed chart inputs from rendering as valid telemetry.
- Added null/non-finite sample handling and chart downsampling.
- Added configured-target wording for sensor rates where the mock/API field identifies a target.
- Added unit/rate unknown fallbacks.
- Added last successful update and stale-data indicators.
- Added a bounded REST polling loop that continues retrying after failures.
- Added `.env.example`, frontend contract documentation, and focused Node contract tests.
- Added a `test` package script.

## Important integration note

No live Backend source or callable Signal Processing implementation was available
for runtime verification. The frontend now handles the reported REST shape and
fails honestly, but exact live payload compatibility remains cross-team work.

## Verification

- `npm ci`: passed; 140 packages installed.
- `npm test`: passed, 5 tests.
- `npm run build`: passed; Vite produced the production bundle.
- Bundle warning: the main JavaScript bundle exceeds 500 kB and should be code-split if bundle size becomes a deployment requirement.
- `npm audit --omit=dev`: 1 critical and 1 high finding report. A second audit run reported 3 vulnerabilities including `cross-spawn` and `esbuild`.
- `npm audit fix`: no safe non-breaking fix was applied for the critical advisory.
- Git operations were unavailable because the workspace is not a Git worktree.

## Remaining dependencies

| Integration | Required evidence |
|---|---|
| Backend API | Live endpoint/schema verification and CORS/auth behavior |
| Telemetry | Batch/source/unit/orientation/timestamp verification |
| Real-time updates | REST polling evidence or implemented WebSocket/SSE transport |
| Signal Processing | Callable batch adapter and actual result schema |
| Baseline | Physical/simulation-specific validated baseline |
| 3D Digital Twin | Approved sensor coordinates and backend localization evidence |
| Alerts | Live Backend alert records and lifecycle semantics |
| Deployment | Production environment URL, broker/database/TLS configuration |

## Final status

Frontend integration hardening is implemented, but this does not constitute
Hardware-Ready or End-to-End Ready evidence.
