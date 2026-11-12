# Startup loading and completed Analysis persistence

Validated November 12, 2026, in BUG FIX MODE. No version or Git changes.

## Owning-path fixes

Profile restore previously enabled multi-sheet mode and installed the included-sheet list through setters that could immediately stitch worksheets. Saved column mappings were installed afterward, allowing Apply Columns to invalidate that stitch and request another complete read. Restore now explicitly defers both setters' data rebuilds and loads the finalized selection/mapping through the existing background loader. Ordinary interactive mode changes retain immediate stitching.

Completed Analysis already existed in the inspected autosave's active sub-batch and run history. Restart display nevertheless depended on strict mutable input/context signatures. In addition, successful result persistence updated the detached top-level JSON payload rather than consistently updating the active batch payload.

Successful Analysis now freezes its result and transferred-cycle payload into the active batch's accepted workspace. The root compatibility payload and settings envelope are updated together. Restore selects the active batch, recovers the newest saved run envelope, and hydrates completed output without chemistry. Draft input/column edits and newly transferred draft cycles do not rewrite or hide the accepted result. Dataset/profile ownership remains checked; workspace reset clears accepted state before callbacks can query outgoing caches. A subsequent successful Analysis run replaces the accepted snapshot. Planning snapshots retain this Analysis workspace too.

## Validation

- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=short -x tests/test_workspace_restore_ownership.py`: **4 passed**. Covers detached root/batch dictionaries, durable completion through the production settings/profile writers, restart hydration, changed drafts, preserved accepted cycles, replacement by a new result, dataset isolation, active-batch/history recovery, one final load per sheet with backend-tagged spies, and unchanged interactive mode loading.
- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=short -x tests/test_profile_batches.py -k "analysis_runs_stay_with_batch or existing_profile_analysis_regressions or planning_output_persists_and_restores"`: **3 passed**, 8 deselected. Covers existing Analysis history isolation, profile-envelope persistence, and Planning disk restoration.
- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=short -x tests/test_excel_native_reader.py -k routing_fallback_and_rescan`: **1 passed**, 12 deselected. Uses the installed Rust reader and verifies fresh reads, native-error fallback, and Python-only routing. No Rust kernel changes or Cargo rebuild were needed for persistence/load orchestration.
- A direct, read-only check of the actual autosave recovered the active batch's **7 Analysis timeline rows**, despite edited draft columns, without chemistry or writes to user profiles.
- Scoped `compile`/AST checks and function-docstring audit: **passed**. Fourteen extracted regions covered the changed helpers and restore/reset blocks. New test functions were exercised by pytest.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_workspace_restore_ownership.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe format --target-version py312 --check .tmp_patch_validation tests/test_workspace_restore_ownership.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_workspace_restore_ownership.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: **passed**.

The initial existing-test selection (`-k "analysis or planning_output"`) encountered an incompatible legacy harness in `test_analysis_input_restore_updates_bound_controls`: it lacks `_settings_dict`, required by the existing restore implementation, and still expects three model-sync calls although production now synchronizes once. That test was left unchanged; the applicable checks above passed. No broad suite or live full-workspace restart was performed. Actual startup time savings were not benchmarked.

Temporary patch-validation snippets were removed after checking. User manual and repository recovery checkpoints were updated.

Suggested commit message: `Deferred duplicate startup sheet loads and persisted completed Analysis in its active batch`
