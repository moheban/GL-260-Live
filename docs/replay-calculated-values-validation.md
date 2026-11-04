# Replay calculated-values validation

Completed November 4, 2026. This change reuses existing replay mass calibration without changing numerical algorithms or Rust code. No version or git actions were performed.

## Patched scope

Checked the new calculated-values tile, read-only refresh and VDW adoption methods; replay mass prompt; Analysis payload/result setters; cycle-view refresh; workspace clearing; profile plot-settings collection/restoration; and the Gas Model card. Only the changed tile-wiring and label blocks were extracted from the large workflow and legacy Plot Settings builders. The current and legacy gas fields both say ?Gas Headspace Volume (L)?.

## Commands and results

All commands ran from the repository root. Extracted snippets were temporary and removed after validation.

- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=line tests/test_replay_calculated_values.py tests/test_replay_mass_continuation.py::test_replay_prompt_routes_once tests/test_replay_mass_continuation.py::test_mass_round_trip_and_fallback`: six checks passed; two initially failed because test setup attempted to replace a runtime global that the headless fixture does not initialize.
- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=line tests/test_replay_calculated_values.py -k "accepted_mass or invalid_headspace"`: both corrected checks passed, two deselected. The fix initialized the fixture global with `raising=False`; production expectations were retained. All eight selected behavioral checks passed across these targeted runs.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_replay_calculated_values.py`: passed. Undefined names are checked in the full application rather than extracted class methods.
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_replay_calculated_values.py`: passed.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_replay_calculated_values.py`: passed.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: passed.
- `.\.venv-314t\Scripts\python.exe -`: focused scripts compiled extracted patched blocks, checked 17 function docstrings, verified production/snippet equality, confirmed profile gas-volume snapshot precision/isolation, and exercised saved-result restoration, fresh-cycle invalidation and workspace clearing. Passed.

Behavioral evidence covers accepted calibration updating UI/settings/runtime to gas headspace while keeping total vessel volume separate, invalid-volume rejection without mutation, read-only rendering, a real Tk tile below target controls, replay decline/cancellation, a single accepted Analysis rerun, and existing routed/forced-Python calibration consistency.

The fresh-cycle invalidation refinement was checked directly against the final extracted production method; the corresponding pytest assertion was also added for future runs.

## Limitations

No interactive end-to-end replay against the user's workbook was performed. The GUI must be restarted to load these changes. Existing calibration math and its Rust/Python routing remain unchanged, so no Cargo build or rebuild was required.
