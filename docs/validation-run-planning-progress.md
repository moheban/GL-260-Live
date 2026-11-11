# Run isolation and live charge-plan validation

Mode: BUG FIX MODE. No version changes or Git actions.

Implemented owning-path resets for profile/batch chemistry inputs, workflow drafts, measured-cycle payloads, marker state, results, queued projections, and reference learning. Reused existing Rust-routed inventory/calibration and Python fallback solvers for live measured-cycle replanning, manual-marker transfer rows, guard measurements and charge recommendations. Shared endpoint pH through canonical Tk variables and legacy settings aliases. Added charge/progress display, batch title expansion and minimum-width tile reflow with horizontal access.

Validation commands (PowerShell, repository root):

- `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; python -m pytest -x -q --tb=short tests/test_run_planning_progress.py tests/test_planning_partial_endpoint.py tests/test_profile_batches.py -k 'not analysis_input_restore_updates_bound_controls'`: 23 passed, 1 deselected (305.73 s, before the final gas-mass/manual-marker additions).
- `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; python -m pytest -x -q --tb=short tests/test_run_planning_progress.py tests/test_planning_partial_endpoint.py`: 15 passed (123.28 s), including selected-gas-mass conversion and native/fallback measured-pressure consistency.
- Final focused manual-marker/reset checks and final static results are recorded below.
- `python -m ruff check --target-version py312 tests/test_run_planning_progress.py`: passed.
- `python -m ruff format --target-version py312 --check tests/test_run_planning_progress.py`: formatting checked on the newly added test file only.
- Patched production statements/functions were extracted to an external temporary directory, dedented, parsed, and compiled with function/loop context. New/modified extracted functions were checked for docstrings. No whole-file Python AST compilation was required. `python -m ruff check --target-version py312 --select E9,F401,F811,F822,F823 <temporary-snippets>`; `python -m ruff format --target-version py312 --check <temporary-snippets>`; `python -m ruff check --target-version py312 --select E9,F401,F811 <temporary-snippets>`: passed. The final exact block ranges are recorded below. Full configured lint on context-free extracted statements additionally reports long legacy comments/strings and out-of-context return/continue artifacts; the authoritative scoped checks select applicable binding/syntax/import rules and check formatting separately.
- `python -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: passed. This is the explicitly required entire-entry undefined-name check.

The existing `test_analysis_input_restore_updates_bound_controls` harness lacks `_settings_dict` and fails before the restore behavior can run. Executing the same method extracted from the pre-edit source reproduced the identical AttributeError. That test was not weakened; the new production-binding/Tcl restore check covers fresh state and shared targets with a complete harness.

Cargo preflight: `Get-Command cargo` resolved `C:\Users\mmoheban\.cargo\bin\cargo.exe`; both `cargo --version` and the explicit user Cargo path reported Cargo 1.93.1. No Rust source changes or Cargo build were needed: the orchestration delegates numerical inventory and calibration to existing native/fallback kernels, and the focused suite exercises wrapper/fallback consistency.

Limitations: the user's exact dataset and a complete interactive application walkthrough were not available for visual verification. Geometry checks cover measured minimum widths; the suite also includes real Tk batch controls. Remaining dosing accuracy depends on measured net uptake, equilibrated pH, instrument calibration and process conditions. No new claim of measurement precision is inferred from displayed decimal places.

## Final checks

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -x -q --tb=short tests/test_run_planning_progress.py -k "manual_marker or workspace_clear"`: 2 passed, 7 deselected (82.73 s).
- Final production extraction: 55 patched statement/function blocks; syntax, documented functions, critical binding/import lint and formatting passed. Final whole-entry F821 passed.
- New test file: default configured Ruff lint, formatting check, import check, compilation and function-docstring checks passed.
- Extraction/validation driver invoked as `python -u "$env:TEMP\gl260_validate_patch.py"`; final extracted directory was `C:\Users\mmoheban\AppData\Local\Temp\gl260_patch_validation_n613rzga`. Driver and snippets were temporary and removed after checks.
- Final production line ranges: [[1723, 1730], [1733, 1739], [1743, 1759], [1773, 1773], [7018, 7018], [29768, 29785], [29786, 29786], [29827, 29827], [29925, 29931], [29951, 29963], [150871, 150905], [150914, 150927], [150939, 151012], [151197, 151268], [153626, 153632], [153641, 153832], [153834, 153884], [168790, 168790], [169013, 169363], [175109, 175114], [175115, 175122], [175425, 175425], [175443, 175443], [176439, 176446], [176447, 176456], [176463, 176473], [177089, 177089], [177721, 177728], [177778, 177778], [177805, 177816], [180284, 180285], [182198, 182216], [182222, 182229], [182256, 182261], [183618, 183625], [190531, 190548], [195290, 197859], [200843, 200912], [200914, 200993], [200995, 201132], [201134, 201213], [201215, 201281], [201299, 201300], [210706, 210706], [210780, 210780], [210785, 210785], [210788, 210788], [215745, 215745], [215750, 215750], [215912, 215918], [215948, 215948], [219271, 220314], [220486, 220586], [220613, 220616], [222800, 222800]].
- Suggested commit: `Isolated fresh runs and added live measured-cycle charge planning`.
- Temporary patch snippets, driver, baseline copy and scope metadata were deleted; absence was verified before handoff. Cleanup used individual file unlink and empty-directory removal.

## Verified CO2 entry after reopening Planning

The saved Planning form contained a `SolubilityInputs(...)` string because the
generic settings sanitizer stringified its dataclass. Batch restore then wrapped
that string in `SolubilitySolverInputs` without reconstructing the inner object.
Verified mass entry successfully calibrated headspace, but its queued projection
failed on `solver_inputs.params.temperature_c`. The existing persistence test
stubbed solver construction and used a form without parameters, so it could not
detect the invalid inner type.

`_collect_planning_workspace` now stores parameter fields as a JSON mapping,
without modifying the live form. `_restore_planning_form` reconstructs typed
parameters at the persistence boundary. It also supports existing dataclass repr
strings using a restricted constructor shape and `ast.literal_eval` for individual
keyword values; profile expressions are never executed. `_batch_apply_analysis_state`
uses that reconstructed form before preparing solver inputs. Invalid saved
parameters raise ValueError before asynchronous calculation. No chemistry kernel
or Rust API changed: this is Python object serialization, with the existing
native/fallback computation paths retained.

Validation passed (PowerShell, repository root):

- `$env:PYTHON_GIL='1'; $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv-314t\Scripts\python.exe -m pytest -q tests/test_planning_cycle_measurement.py tests/test_profile_batches.py::test_planning_output_persists_and_restores tests/test_run_planning_progress.py::test_real_cycles_keep_measured_pressure_and_dose`
  returned **9 passed in 179.08 s**. Tests cover cancellation, new/legacy JSON
  round trips followed by real mass entry/calibration/replanning, rejected
  executable legacy values, actual typed solver restoration from disk, unchanged
  live inputs, other-Batch preservation, and native/Python fallback consistency.
  Only UI and worker dispatch are stubbed in the measurement integration checks;
  the production mass callback, calibration, debounce and generator execute.
- A read-only extraction of `_restore_planning_form` recovered both affected
  forms in the actual autosave, each preserving temperature 42.04202611138655 °C.
  No profile or settings files were written by that check.
- Patched functions were extracted, compiled with Python `compile`, and checked
  for docstrings, including their nested callbacks. Scope: the three production
  functions above, `test_planning_output_persists_and_restores`,
  `test_restored_plan_accepts_verified_mass`, and
  `test_planning_parameter_restore_rejects_executable_values`, plus the added
  `json` import. Temporary snippets lived under
  `C:\Users\mmoheban\AppData\Local\Temp\gl260_planning_params_rz2jctyp`.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 <snippets>`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check <snippets>`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 <snippets>`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

`<snippets>` expanded to the three extracted source-named files in that temporary
directory. Initial scoped checks found one long new assertion and snippet-only
import spacing; both were corrected and all final checks passed. Temporary
directories were automatically removed even on failed checks. No Rust build/test
commands were needed for this Python persistence fix; existing installed-backend
routing and forced Python fallback were exercised instead. Full interactive
measurement entry remains unverified; restarting loads the corrected restore
logic. No versions or Git state were changed.

Suggested commit: `Fixed restored Planning parameters for verified CO2 replanning`.
