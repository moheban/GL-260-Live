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

## Autosave restore trapped in loading-feedback paint

The live v4.19.0 process remained at 84% with restore running, no restore worker,
no pending column apply, and no autosave-completion timer. Two read-only CPython
stack snapshots located the same suspended call: autosave restore applied the
saved Planning workspace, rendered its timeline, opened layout-verification
feedback, and entered `widget.update()` in `_paint_loading_feedback`. Recurring
Tk timers continued running inside that nested event pump while the restore
caller could not resume. This was an event-loop stall, not workbook computation.

The paint helper now settles idle drawing and dispatches at most 32 window
events with `WINDOW_EVENTS | DONT_WAIT`. It leaves timer and worker-completion
callbacks to the owning main loop. The existing main-thread check, reentrancy
guard and error cleanup remain in place. Startup restore/readiness gates and
saved Planning results are preserved. This UI event-dispatch correction requires
no Rust-core change or rebuild.

Validation passed:

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` with
  `.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_startup_release_restore.py`
  returned 12 passed. The two added checks exercise a perpetual window-event
  queue with stubs and a real hidden Tk root with 100 self-renewing timers.
  Painting returns without running the timers; the normal event pump runs them.
- Python `compile` and AST docstring checks covered only the modified paint
  method and two new tests, including the nested timer callback.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 <snippet>`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check <snippet>`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 <snippet>`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

`<snippet>` was a temporary `patched_blocks.py` containing those three functions
and their relevant imports, removed automatically after checks. A first snippet
had import spacing corrected; final checks above passed. Full-source AST
extraction was replaced by scoped extraction to avoid unnecessary parsing cost.
The already-running process retains the old implementation and needs a restart.
A full restored-workspace launch with the fix has not been verified. No version
or Git actions were performed.

Suggested commit message: Fixed startup restore stalling in nested loading paint.
