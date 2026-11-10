# Any-cycle Planning measurements

The existing Planning measurement callback had no guard-cycle restriction, but
its button and dialog wording implied one. The button now says **Enter cycle pH /
verified CO2 consumption** and the dialog explicitly identifies the latest
imported completed cycle. Existing pH continuation, cumulative-mass calibration,
cancellation behavior and automatic guard reminders remain unchanged. This is
UI-only work; Rust expansion/build and solver parity checks are exempt.

Four focused checks execute the production callback with UI stubs for pH and
mass entry after cycles 1 and 3. They check dialog routing, interval wording and
preservation of payload/guidance on cancellation. They do not retest unchanged
chemistry solvers or establish full interactive Tk behavior.

Passed commands:

- Python `compile` on the extracted measurement callback, button block and new
  test file; `ast.get_docstring` for modified/new functions.
- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `ruff format --target-version py312 --check .tmp_patch_validation`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- With `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`,
  `.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_planning_cycle_measurement.py`
  (4 passed).

Only `_prompt_planning_guard_measurement`, its button block and the new test file
were extracted for patch validation. Temporary artifacts were removed afterward.
No version changes or Git actions were performed.

Suggested commit message: Clarified Planning measurement entry after any cycle.
