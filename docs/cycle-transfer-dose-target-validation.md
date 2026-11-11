# Cycle transfer and dose target correction (2026-11-11)

Bug fix mode; no version change or Git actions.

## Cause and correction

The saved Analysis result contained six distinct cycles, while overlapping
event-loop refreshes could each insert their queued rows after clearing the same
Treeview. Table and callout chunks now retain widget ownership tokens. Superseded
chunks complete without writing; staged rendering suppresses their stale callout
and layout work while preserving workflow completion callbacks.

The 796.95655 g target originated in generic bicarbonate guidance, which could
override the selected finite Pitzer pH model in the dashboard. Analysis dosing
now inverts the selected Pitzer forward model and verifies the target crossing.
The same target controls timeline remaining uptake, dashboard guidance, dosing
curves, and slider previews. The cycle worker also receives the transferred gas
molar mass instead of silently defaulting to ordinary CO2.

For the saved recipe (1103 g NaOH, 2100 g water, 2.5 L solution, 29.804158 C,
target pH 11.2, gas molar mass 45.0095 g/mol), native and Python routes both
resolve 634.78967 g total CO2. Against 630.22643 g already recorded, the modeled
remaining amount is 4.56324 g. This is a computed endpoint, not a new measured
uptake or an overwrite of the user's saved measurements.

Existing measured-pH calibration precedence and legacy non-Pitzer guidance are
retained. The existing Rust `pitzer_solve_total_carbon_core` handles the forward
chemistry; its Python fallback remains active. No new Rust kernel or rebuild is
needed for this Python routing/integration correction. Toolchain preflight found
`C:\Users\mmoheban\.cargo\bin\cargo.exe`, confirmed the executable exists, and
returned `cargo 1.93.1 (083ac5135 2025-12-15)` from `cargo --version`.

## Validation

Using `.\.venv-314t\Scripts\python.exe`:

- `-m pytest -q tests/test_analysis_without_anchor.py tests/test_shared_speciation_inputs.py`:
  15 passed, covering the production worker, missing/stale anchors, fallback and
  shared input collection.
- `-m pytest -q tests/test_cycle_transfer_target.py`: five passed, covering native
  and Python target inversion, isotope conversion, slider preview, the six-cycle
  worker/dashboard/timeline, and overlapping table/callout writes.
- Final render completion refinements: `-m pytest -q tests/test_cycle_transfer_target.py -k latest`:
  two passed, three deselected; includes staged completion and callout ownership.
- Patched-region syntax: Python `compile(text, path, "exec")` over the extracted
  snippets and the new test file; no full-entry syntax/lint sweep.
- `-m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_cycle_transfer_target.py`
- `-m ruff format --target-version py312 --check .tmp_patch_validation tests/test_cycle_transfer_target.py`
- `-m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_cycle_transfer_target.py`
- `-m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Final patched syntax, lint, formatting, import hygiene and full-entry F821 checks
all passed. The validation directory was deleted in a `finally` cleanup and its
absence was verified.

Snippet scope: new model inverse; changed guidance signature, isotope conversion,
native ledger call, selected-model guidance/curve/math/evaluation blocks; timeline
target routing; dashboard target selection; solver guidance call; cycle worker
context; tree/callout/staged rendering methods; slider handler. All modified
functions retain purpose/input/output/side-effect/error documentation. Temporary
patch snippets are removed before handoff.

Interactive Tk behavior and a full reopened workspace remain unverified. Restart
the application and send the cycles again to replace cached pre-fix results.
