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

## Hidden optional tabs: follow-up correction

The reported screenshots identified a separate blocker: Reaction Dashboard was
intentionally disabled in preferences (`show_reaction_dashboard_tab: false`), but
the startup gate unconditionally required its notebook attachment. Warmup could
therefore finish and immediately be rejected by readiness, restarting on the next
poll. Readiness now uses the existing `_tab_is_visible` policy shared with
notebook reconstruction. The cache identity includes visibility so preference
changes cannot reuse a readiness result for a different expected set of tabs.
No preferences are rewritten and enabled-but-missing tabs still fail closed.

The new parametrized test executes production readiness, visibility, cache and
startup poll methods with UI stubs for both Reaction Dashboard and Advanced
Speciation. It checks hidden-tab success, enabled-but-detached failure, cache
invalidation in both directions, attachment recovery, final Data-tab handoff and
splash removal scheduling. The same pytest command above passed all 10 tests.

Scoped syntax/docstring, lint, format and import checks used the commands above
with snippets containing only `_startup_visible_tabs_ready_for_interaction`,
`_startup_visible_tabs_ready_for_interaction_cached` and the new test
`test_startup_readiness_respects_hidden_optional_tab`. Whole-entry F821 passed.
Temporary snippets were removed. Full live Tk startup remains unverified;
Rust is exempt because this change only affects UI readiness policy.

Suggested commit message: Fixed startup readiness blocking on hidden optional tabs.
