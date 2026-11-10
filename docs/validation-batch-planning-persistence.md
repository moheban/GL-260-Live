# Batch Planning persistence validation

BUG FIX MODE. No version or Git actions.

Cause: batch snapshots retained chemistry inputs and Analysis results, but omitted Planning payloads/results. Workspace reset correctly cleared runtime caches, leaving no Planning output to restore.

Changed blocks in the main entry: `_batch_collect_analysis_state`, `_collect_planning_workspace`, `_persist_planning_workspace`, `_batch_apply_analysis_state`, `_set_cycle_payload_for_workflow`. Added focused test `test_planning_output_persists_and_restores` in `tests/test_profile_batches.py`.

The snapshot now includes JSON-safe Planning output, accepted form, forecast and continuation state. Completed output writes into the active batch while preserving other batches. Restore reconstructs typed solver inputs from the accepted form and hydrates workflow caches without rerunning chemistry. Legacy profiles omit the optional slot. Existing reset clears absent results. Computation and native/fallback dispatch are unchanged; no Rust build is applicable to this persistence/UI edit.

Commands (temporary snippets contain only the five modified methods and added test):

- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- Patched snippets compiled with Python `compile`; modified methods and test docstrings inspected.
- With `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`: `.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_profile_batches.py -k "planning_output or existing_profile_analysis" --tb=short` (Analysis passed; initial new-test mock lacked production sanitizer keyword support).
- Rerun after binding the production sanitizer: `.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_profile_batches.py -k planning_output --tb=short`.

Live full-application dataset reopening remains unverified. Focused tests use temporary profile JSON and production persistence/restore methods; chemistry is not recalculated. Broad tests were not run because this change affects persisted UI state only.

Final results: focused Planning disk/restore/isolation/transition check passed (1 passed); existing Analysis persistence check passed. Scoped syntax/docstring, lint, formatting, import hygiene and whole-entry F821 passed. Temporary patch snippets were removed and absence verified.
