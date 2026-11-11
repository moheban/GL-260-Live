# Shared charge pressure and progress validation (2026-11-11)

Bug fix mode. No version changes or Git actions.

## Owning-path correction

Analysis continuation used the latest observed trough, while the pressure list
created for live Planning assumed future drawdown to 0 PSIg. A negative observed
trough explains the approximately 7 PSI disagreement reported for cycle 7.
Planning also recomputed historical inventory even when accepted measured uptake
was available. The production Planning generator now retains accepted measured
moles and carries the observed trough into both forward gas inventory and inverse
partial-charge pressure. Fresh pressure-list scenarios retain their 0 PSIg basis.

Both paths reuse the existing Rust/Python pressure inventory and partial-charge
kernels; native source changes and a rebuild are unnecessary. Preflight resolved
`C:\Users\mmoheban\.cargo\bin\cargo.exe`, confirmed its existence, and
`cargo --version` returned `cargo 1.93.1 (083ac5135 2025-12-15)`.

Accepted Analysis continuations publish shared forecast totals, charge schedules,
Planning forecast caches, text and progress cards. Planning paints retain the
accepted continuation. Both tabs own their widgets while consuming the same row
source and measurement callback. Cards show completed cycles, recorded uptake,
verified cumulative mass when present, planned doses and pressure/trough values.
Workspace clearing clears both hosts. pH entry updates Analysis's anchor editor;
pH and verified-mass entry rerun Analysis when its production runner is available.

## Focused validation

All commands use `.\.venv-314t\Scripts\python.exe`:

- `-m pytest -q tests/test_run_planning_progress.py tests/test_cycle_transfer_target.py --disable-warnings --tb=short`: 14 passed.
- `-m pytest -q tests/test_shared_charge_progress.py --disable-warnings --tb=short`: initial three checks passed; native and Python cycle-7 pressure agreement and shared renderer dispatch.
- `-m pytest -q tests/test_shared_charge_progress.py tests/test_planning_cycle_measurement.py --disable-warnings --tb=short`: 12 passed, including measurement persistence, pH anchor/rerun routing and accepted Analysis publication.
- `-` with extracted final shared methods: passed forecast-total/endpoint/cache consistency and real renderer routing with widget substitutes, including verified and planned quantities.
- `-` with extracted patched statements: Python `compile` passed for 38 scoped blocks and the new test file. All nine modified/new production methods retain purpose/input/output/side-effect/error documentation.
- `-m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_shared_charge_progress.py`: passed.
- `-m ruff format --target-version py312 --check .tmp_patch_validation tests/test_shared_charge_progress.py`: passed after formatting and removing snippet-only trailing blank lines.
- `-m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_shared_charge_progress.py`: passed.
- `-m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: passed.

Snippet scope: workspace host reset, shared Analysis card construction and pressure
help text, Analysis result publication, shared rows and widget renderers, measurement
anchor/rerun routing, Planning continuation retention and measured-inventory/
partial-pressure solver changes. Undefined names are checked on the entire entry
file, not the context-free snippets. No full-file or repository lint was run.

The tests isolate settings and do not edit user measurements. Interactive desktop
layout and reopening the user's exact saved workspace were not exercised. Restart
and recompute Analysis/Planning to replace cached pre-fix results. Broad unrelated
regression suites were omitted in favor of owning-path and fallback checks.
Temporary validation snippets and extraction artifacts are removed before handoff.
