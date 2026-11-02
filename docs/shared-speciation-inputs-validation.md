# Shared speciation inputs validation — 2026-11-02

## Changes

- Moved editable model selection and batch inputs above the workflow notebook.
- Mirrored live model choices across workflow settings while preserving frozen forms.
- Shared NaOH, liquid-volume, and vessel-volume aliases; retained independent carbonate water mass and liquor volume.
- Explicitly included solvent inputs in shared form collection and invalidated cached forms on every observed input edit, including cycle imports.
- Captured the live CO2 molar mass in each form rather than relying on an older saved gas value. Planning now distinguishes a matching verified reference from a model-only forecast.
- Isolated the integration-test application fixture's import-time and later settings writes in pytest's temporary directory.

## Friday comparison

Compared against `b4d5442` (October 30, 2026, 11:09 EDT), the last Friday commit, and inspected its changes through `d0d43a6`.

The Planning generator, selected-model pH predictor, gas-mass resolver, and verified-response application function are unchanged from Friday. The intervening Rust changes register the worksheet reader; they do not change chemistry kernels. The form-collector differences are this task's shared-input additions.

The confirmed isotope reference, routed through the actual shared form collector and Planning generator, produces **4.902695 equivalent cycles: four full charges and a fifth partial**, about **639.987 g** at pH **11.4**. The Python fallback agrees with the routed backend. The test deliberately retains stale ordinary-CO2 settings and supplies the live 45.002 g/mol isotope value, proving that the visible input reaches reference matching.

## Validation scope and commands

Commands used the repository's `.venv-314t/Scripts/python.exe`.

- `-m pytest -q -s tests/test_shared_speciation_inputs.py tests/test_verified_ph_planning.py tests/test_planning_partial_endpoint.py tests/test_analysis_without_anchor.py`: 19 passed, 2 failed because the new harness omitted the derived carbon-basis input normally created by the UI. Corrected the harness to call the production mass-sync callback; did not weaken assertions.
- `-m pytest -q -x tests/test_shared_speciation_inputs.py`: all 5 passed after that correction and the cached-form invalidation fix.
- `-m pytest -q tests/test_carbonate_analysis_saturation.py tests/test_analysis_without_anchor.py`: all 9 passed on the final implementation, including selected-model pH ownership, finite Pitzer speciation, unanchored Analysis, and worker error handling.
- `-m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_shared_speciation_inputs.py`: passed after fixing scoped import/comment formatting.
- `-m ruff format --target-version py312 --check .tmp_patch_validation tests/test_shared_speciation_inputs.py`: passed.
- `-m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_shared_speciation_inputs.py`: passed.
- `-m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: passed. This was the only full-file lint check.
- Python `compile(...)` and AST docstring inspection covered extracted edited blocks. Syntax compilation also covered the modified UI-builder, form-collector, and forecast-summary functions without linting their unmodified bodies.

The direct observer test confirms that an input edit discards a cached Analysis form with missing water. The collector then reads the entered 2200 g and 2.51 L. This addresses the stale-form path rather than replacing the error message or inventing a water value.

Extracted lint blocks: persistent recipe variables; input observer and nested trace callback; shared/legacy model synchronization; solvent entry enablement; input-grid/model-frame helpers; shared panel and headspace placement; gas/shared-field collection; forecast reference message; isolated test fixture. The new test module was checked in full. Temporary snippets are removed before handoff.

No Rust source or equations changed; existing native wrappers and Python fallback were exercised without a rebuild. No version, commit, branch, or release changes were made. Full interactive application startup/layout inspection was not performed.

## Settings incident and recovery

The pre-existing integration fixture allowed a backend health check to save a monkeypatched settings dictionary over the live settings file. This occurred during this task's initial test run. Subsequent tests use an isolated settings path, including during module import.

Available configuration was recovered from the pre-incident 11:53 workspace autosave, the durable confirmed-reference library, and exact input values read before testing. Recovery is **partial**, not a byte-for-byte restoration of every preference. Original recovery sources and a description are preserved in `.Settings/recovery-20261102`; saved profiles were not modified. The recovered live file remained unchanged during the isolated shared-input tests (SHA256 `f8f09f1303fdbe1cea724c73595f23811ee5a715b44de74d32216de8ef03e9cb`).
