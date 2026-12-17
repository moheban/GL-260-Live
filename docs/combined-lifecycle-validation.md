# Combined plot lifecycle fixes — 2026-12-17

BUG FIX MODE. No version or Git actions. Header and `APP_VERSION` remain
`v5.0.0`. These are UI rendering and interaction changes; Rust computation and
Python fallback selection are unchanged.

## Findings and corrections

### Wrapped-text completion stall

Live inspection of the production workbook found an idle application with its
Combined figure already acknowledged as painted by TkAgg, `fig.stale=True`,
and no pending draw, refresh, legend or layout work. The reveal poll correctly
refused to expose stale pixels but had no work scheduled to clear that state.
Rearming the actual one-shot text audit reproduced the stale state. Its call
to wrapped `Text.get_window_extent()` invokes Matplotlib's
`_get_wrap_line_width()`, which calls `set_rotation_mode('anchor')` and marks
the completed figure stale. The previous simple-text check missed this path.

The audit now measures a shallow artist copy with its stale callback detached.
It retains the figure, renderer and transforms needed for accurate measurement
without propagating measurement side effects to the live artist or axes.
The paint barrier and ordinary rendering paths remain intact.

A direct TkAgg reproduction confirmed that live wrapped-text measurement
invalidated the figure and the corrected audit left the completed draw clean,
reported no missing text, disconnected, and preserved live text/rotation/transform
state. The focused draw took 0.041 seconds; this is not a full-workbook benchmark.
Patched audit AST syntax/docstrings and Ruff lint, format, import hygiene and
required whole-file F821 checks passed. No regression suite was run.

The temporary debugger attachment produced a socket timing table and a Python
`pdb` listener connection-reset traceback; those were diagnostic side effects,
not application rendering exceptions. A diagnostic redraw released the original
production overlay, so that observed reveal time cannot be used as a fresh
generation benchmark. After restarting with the corrected audit, the user
confirmed successful production plot presentation at **16710.4 ms (16.71 s)**.
The earlier blocked run recorded 253394.1 ms, including its idle wait and
diagnostic intervention; that is evidence of the eliminated stall rather than
a controlled drawing-performance comparison.

Validation commands for this follow-up used the repository interpreter:

```text
.\.venv-314t\Scripts\python.exe -X gil=1 -
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F --ignore F821 .tmp_combined_audit.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_combined_audit.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_combined_audit.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
```

The stdin script compiled the extracted audit, checked its function docstrings,
and ran the direct wrapped-text TkAgg reproduction. The temporary snippet
contained only the patched audit and its necessary class indentation. An initial
format check failed; the patched expression was formatted and all checks passed.
Suggested commit message: Fixed wrapped-text audits blocking Combined plot reveal.

- Matplotlib 3.10.9 `CallbackRegistry.blocked()` swaps the callback dictionary
  while retaining the callback index. Registering a new `pick_event` listener
  inside a draw-blocked scope, then collecting its owner after the scope,
  reproduces the reported weakref `KeyError: 'pick_event'`. Combined measurement
  now gates draw dispatch while keeping callback storage live. Other signals,
  callback additions/removals, nested scopes, and exception restoration work
  normally. No library files or exception hooks were patched.
- Combined text used axes-relative y while arrows used pressure values. New
  text, arrows, and callouts now share data-x/axes-y placement. One-time legacy
  conversion uses the previous preview/display axis and preserves x and both
  arrow endpoints. Text keeps its inset; arrow/callout endpoints can reach the
  viewport edge. Other plot types and data-linked elements retain their behavior.
- The empty async placeholder entered final layout, advancing progress to 92%
  before real generation. Placeholder finalization now exits before layout or
  progress changes, and each render request explicitly resets its progress.
- `PlotLayoutManager.solve(allow_draw=False)` still invoked draw-based layout
  health implicitly. Combined measurement solves now defer that pass. Display
  profile application uses one bounded measurement solve; final canvas geometry
  verification remains mandatory. Worker geometry is recorded separately from
  verified final geometry so provisional output cannot bypass the final check.

## Focused validation

The first integration run passed five checks: weak callback lifetime and registry
identity, text/arrow/callout range conversion and renderer updates, and a real
TkAgg install-to-paint/reveal transaction. A subsequent run passed the six
callback/placement/placeholder/progress cases and exposed the implicit draws in
the solver; that production path was corrected before rerunning affected checks.

The final three affected checks passed in 320.27 seconds including application
setup/import. The focused 50,000-point profile measurement was **3.9206 seconds
and 17 full draws** for normal profile application versus **0.3465 seconds and
zero full draws** for deferred application; final verification still performed
its draw-based checks. Placement/drag conversion near the plot edge and the
provisional worker-signature boundary passed. Across the focused runs, all ten
distinct behaviors/cases passed; no broad suite was added or run.

Commands use the repository interpreter. `-X gil=1` limits validation import and
compilation overhead; the initial free-threaded validation attempt was stopped
after prolonged setup, without touching the running user application.

```text
.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q -o faulthandler_timeout=60 tests/test_combined_callback_and_placement.py tests/test_combined_render_completion.py::test_combined_install_paints_after_elements
.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q -s tests/test_combined_callback_and_placement.py
.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q -s tests/test_combined_callback_and_placement.py::test_install_profile_defers_partial_draws_but_keeps_final_verification tests/test_combined_callback_and_placement.py::test_mixed_arrow_endpoints_reach_plot_edge tests/test_combined_callback_and_placement.py::test_worker_geometry_does_not_acknowledge_final_verification
```

Patched-function syntax compilation and docstring checks used Python AST parsing
of extracted functions, including the callback guard, migration, placement,
mouse-coordinate converters, layout solve/profile application, finalization,
render-request orchestration, and worker packet assembly. Only changed regions
and necessary adjacent context were linted. Temporary wrappers normalized
indentation introduced by extraction; production files were not globally
formatted or linted. The full-file F821 check was the required exception.

```text
.\.venv-314t\Scripts\python.exe -X gil=1 -
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F --ignore F821 .tmp_patch_validation tests/test_combined_callback_and_placement.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_combined_callback_and_placement.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_combined_callback_and_placement.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe -X gil=1 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 scripts/build_user_manual.py --check
```

Syntax/docstring, scoped lint, scoped formatting, import hygiene, whole-file
undefined-variable checks, and manual generation/check passed. Initial snippet
extraction had an indentation error in temporary wrapper context; the extraction
was repaired and all checks rerun successfully. Temporary lint extracts were
deleted with `apply_patch`, the empty directory was removed, and directory
absence was verified before handoff.

The full production workbook and its reported 143063.6 ms click-to-reveal time
have not been benchmarked in a restarted application. Focused rendering timings
exclude import/compilation overhead and do not establish a full-workbook runtime.
Broad regression suites and Rust builds were not needed for these UI-only paths.

Suggested commit message: Fixed Combined plot callback cleanup, element placement,
loading progress, and redundant layout rendering.
