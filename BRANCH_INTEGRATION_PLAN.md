# Branch Integration Plan

## Repository verification

- Repository root: `C:\Users\Ahmed Elkhadry\Desktop\StrataTwin\StrataTwin`
- Remote: `https://github.com/MohamedElsayed143/StrataTwin.git`
- Target branch: `develop`
- Current HEAD: `98d2565610d17e764c703f7105109a9116229149`
- `develop` and `origin/develop`: same commit
- Remote fetch completed successfully on 2026-12-11.

## Initial Git safety state

Integration stopped before backup creation or branch merging.

Tracked modifications:

- `README.md`
- `package.json`
- `src/App.jsx`
- `src/Bridge3D.jsx`
- `src/Panels.jsx`
- `src/api.js`
- `src/mock.js`

Important untracked state:

- `backend/`, including `backend/.env` and backend Python source/cache files
- `Data/`
- `Docs/`
- `FRONTEND_*.md`
- `src/contracts.js`
- `test/contracts.test.js`
- `.env.example`

The backend environment file is untracked. It contains credential-bearing
configuration and must not be committed or printed. The repository must use
placeholders in tracked examples and rotate any exposed credential.

Because the worktree is dirty and includes `backend/`, frontend source, Data,
and documentation paths that overlap approved source branches, it is not safe
to create a merge point or merge branches without risking untracked-file
overwrites or loss of existing work.

## Backup branch

No backup branch was created. The proposed
`backup/develop-before-full-integration` name is currently unused, but the
instructions require the worktree to be clean and safe first.

## Approved source branches

| Branch | HEAD | Merge base | Divergence | Main implementation | Risk | Recommendation |
|---|---|---|---|---|---|---|
| `feature/backend-data-architecture` | `b17bb0867b3416364ef0e112e46bfafc45a1984c` | `2cb48560d0285a42ce723555b7b28a63b37448c4` | 41 develop / 5 branch commits | FastAPI, SQLAlchemy/Alembic, batch MQTT ingestion, dashboard REST routes, tests | Untracked `backend/` overlap; secret-bearing local `.env`; 37 source paths | Hold |
| `feature/signal-processing` | `c7964fda244d782c571ee2b8dab2c2e9294fb116` | `98d2565610d17e764c703f7105109a9116229149` | 0 develop / 3 branch commits | Offline/callable processing interface, FFT/PSD, baselines, tests | Deletes frontend/package files in the branch diff | Blocked |
| `Hardware-&-Embedded-Systems` | `17661a3da7e891614fa59c102140ac5e57dce666` | `2bf2457a4ed17fde407b28ba2a966b5dea318f8d` | 1 develop / 17 branch commits | ESP32 virtual/physical ADXL345 firmware and telemetry contract | Overlaps README, Data, Docs, and Firmware; live physical validation absent | Hold |
| `Simulation-and-Bridge-Modeling` | `eae443fb71f659b95b0b9726d04d7bf708be5dd0` | `98d2565610d17e764c703f7105109a9116229149` | 0 develop / 3 branch commits | Reduced-order bridge simulation and generated datasets | Remote-only branch identity; adds large generated data; README overlap | Hold |

## Discovered but unapproved branches

- `feature/backend-correction` exists locally and points to the same commit as
  `develop`; no merge is needed or authorized.
- `feature/Signal-Processing-Research` exists as a stale local branch at
  `139fdf73d99e3321de42e71249272e1c639600fc` and its remote was deleted after
  fetch. It is not one of the four approved source branches.

These unapproved branches must not be merged.

## Dependency and proposed merge order

Proposed order remains:

1. Backend
2. Signal Processing
3. Hardware
4. Simulation

This order is only a proposal. Integration is paused. Signal Processing must
be resolved before merging because its current branch removes Frontend files.
Backend and Hardware contracts must also be reviewed against each other:

- Backend batch payload is strict and rejects extra fields.
- Hardware adds fields including `boot_id`, `sample_timestamps_us`,
  `axis_orientation`, `units`, and batch timing metadata.
- Physical identity is `ADXL345`; virtual identity is `ADXL345_Mock`.
- Physical baseline, axis, unit, and sampling timing require confirmation.

## Security concerns

- `backend/.env` is untracked and credential-bearing.
- No secret values were read into reports or terminal output.
- Backend `.env.example` contains only key names/placeholders in the branch.
- Generated Python caches and pytest caches are present and must remain excluded.

## Integration result

**INTEGRATION STOPPED — PROJECT LEADER ACTION REQUIRED**

No backup branch, merge commit, source branch merge, merge conflict resolution,
or source branch deletion was performed.
