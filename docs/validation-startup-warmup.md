# Startup warmup completion

The splash warmup yielded when its time budget expired even after consuming the
last visible tab. The continuation then treated the empty queue as a fresh pass,
repopulating the tabs without setting completion. A slow final tab could repeat
this indefinitely. Warmup now yields only when unvisited tabs remain, allowing
the existing Data-tab handoff and completion assignment to run after the last tab.

Focused production-method checks cover one slow tab and three slow tabs across
budgeted continuations. Both verify each tab is visited once, the queue drains,
Data is selected, completion is set, and no continuation remains queued.

Validation commands (all passed):

- Patched functions were extracted, compiled with Python `compile`, and checked
  for docstrings using `ast.get_docstring`.
- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `ruff format --target-version py312 --check .tmp_patch_validation`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- With `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`:
  `.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_startup_release_restore.py`
  (8 passed).

The temporary directory contained only the modified production warmup method and
the new parametrized test function. It was removed after validation. An existing
long line in the modified method was wrapped to satisfy scoped lint/format checks.
No full application launch or exact restored-workspace walkthrough was performed.
This is UI scheduling work; Rust-core expansion and build checks are exempt.
Versions and Git state were not changed.

Suggested commit message: Fixed startup tab warmup looping after budget exhaustion.
