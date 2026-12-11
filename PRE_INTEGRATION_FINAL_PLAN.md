# Pre-Integration Final Plan

## Safety summary

The repository is verified at `develop`, HEAD
`98d2565610d17e764c703f7105109a9116229149`, with `origin/develop` at the same
HEAD. The worktree is dirty and no merge is authorized in this phase.

No merge, commit, push, reset, clean, stash, rebase, branch switch, branch
modification, or source-branch deletion occurred.

## What is safe to preserve

- The tracked Frontend modifications in `README.md`, `package.json`, and
  `src/App.jsx`, `src/Bridge3D.jsx`, `src/Panels.jsx`, `src/api.js`,
  `src/mock.js`.
- Untracked remediation files: `src/contracts.js`,
  `test/contracts.test.js`, `.env.example`, and three Frontend reports.
- The local `backend/.env` file and backend cache directories.
- Existing integration and review reports.
- Simulation source and approved simulation documentation/datasets.

The Frontend modifications should be externally snapshotted before any merge.
Do not use `git add .` or commit them as part of a blind integration operation.

## What is unsafe to merge now

1. `feature/signal-processing` in its current state, because commit
   `c7964fd` deletes 11 Frontend/package files.
2. `feature/backend-data-architecture` while the local untracked backend tree
   and credential-bearing `.env` have not been preserved and reviewed.
3. Hardware until the strict Backend payload is aligned with approved Hardware
   metadata fields.
4. Simulation until repository hygiene decisions identify canonical tracked
   data versus generated output.

## Branch-owner corrections

The Signal Processing branch owner should:

- remove the 11 Frontend deletions from the branch
- preserve the callable processing interface and tests
- verify the branch diff against `develop`
- leave package/Frontend ownership untouched except for the required restoration

The Backend owner should:

- preserve the strict Pydantic extra-field policy
- approve an explicit list of Hardware metadata fields
- add tests for each metadata field
- keep physical/simulation and unit/axis metadata intact

The Hardware owner should:

- confirm the canonical batch DTO field list
- confirm `dropped_samples` versus `missed_samples`
- confirm the source, sensor identity, unit, axis, boot, timing, and state fields

The Simulation owner should:

- retain source/config/tests and canonical provenance
- distinguish generated datasets and figures
- avoid presenting simulation outputs as physical measurements

## Project-leader approvals

The project leader must approve:

- the exact canonical Hardware/Backend telemetry DTO
- whether additional timing metadata is stored or only forwarded
- canonical simulation datasets and generated-artifact policy
- a safe recovery method for preserving and later committing the existing
  Frontend remediation

## Recommended future sequence

1. Externally snapshot the dirty worktree.
2. Obtain the backend `.env` ignore protection and verify credential rotation
   needs.
3. Repair `feature/signal-processing` by restoring its deleted Frontend/package
   files only.
4. Align and test Hardware/Backend telemetry fields.
5. Cleanly commit or snapshot the verified Frontend remediation on `develop`
   under project authority.
6. Create a backup branch only after the worktree is clean and safe.
7. Merge in dependency order:
   - Backend
   - Signal Processing
   - Hardware
   - Simulation
8. Run component tests and frontend build after each merge.

This order may change if contract testing proves Backend requires Signal
Processing or Simulation changes earlier, but no unapproved architecture change
is needed.

## Merge readiness

| Branch | Readiness |
|---|---|
| `feature/backend-data-architecture` | Blocked until dirty backend state is preserved and contract metadata is aligned |
| `feature/signal-processing` | Blocked until the branch owner restores deleted Frontend/package files |
| `Hardware-&-Embedded-Systems` | Blocked until strict Backend payload compatibility and metadata field names are verified |
| `origin/Simulation-and-Bridge-Modeling` | Safe as a source branch from content perspective, but merge waits for repository-hygiene approval and project sequencing |

No source branch is approved for merge by this cleanup task.
