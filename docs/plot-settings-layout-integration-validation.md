# Plot Settings / layout manager integration — 2026-12-24

BUG FIX MODE. Rendering-only changes; no version, Git, or Rust actions.

## Root causes and corrections

- Shared layout-profile application called `Axis.set_labelpad`, which does not
  exist in Matplotlib. Broad UI error handling hid the resulting AttributeError.
  Profile application now assigns the supported `Axis.labelpad` property for
  primary X/Y, attached right Y, and detached Y axes.
- Detached-label mirroring preferred a temperature-specific fallback even when
  the attached axis represented the derivative. Mirroring now resolves the
  attached axis semantic before the legacy role key and actual current padding.
- Combined layout reuse omitted all eight axis bounds, eight manual major/minor
  tick intervals, and the detached-spine offset. These inputs now invalidate the
  spacing signature: changed tick text and spine geometry get a new layout solve,
  while identical inputs retain reuse. No data copies or compute-backend changes
  were introduced.

- Seven tick paths (cycle analysis, both core plots, combined initial/reuse,
  static overview, and current-marker preview) called `minorticks_on()` after
  installing explicit locators. That call replaced requested minor intervals.
  Removing it preserves the already-selected automatic or manual locators.
- The existing suggestion-apply regression harness omitted the two padding
  variables now required by the production UI. The initial run passed 16 cases
  and failed on that missing harness state. Added the actual variable stubs;
  production error handling was not weakened and assertions were retained.

## Coverage and limits

Focused tests exercise real display/export profile application, swapped axes,
mirroring enabled/disabled, all bound/tick signature dependencies, and unchanged
signature stability. An additional check executes all seven edited locator
blocks with real Matplotlib axes in automatic and manual modes. Existing contracts cover X-label clamping, timeline reset
and trace preference retention, Compare side rerendering, and measured combined
suggestions updating their owning profile. Existing rendered timeline and
colorbar suites cover preview retargeting, fixed legends, and final geometry.

This is focused automated integration coverage, not exhaustive visual acceptance
of every combination of Plot Settings. The running user application must be
restarted to load these changes; production-workbook preview/export and physical
printing remain manual acceptance checks.

## Validation commands

All commands use `.\.venv-314t\Scripts\python.exe -X gil=1`.

- `-m pytest -q tests/test_plot_settings_layout_integration.py tests/test_timeline_layout_refresh.py tests/test_combined_colorbar_layout.py`
- Stdin Python AST extraction/compile and docstring check of modified functions,
  edited padding block and the new test file.
- `-m ruff check --target-version py312 --select E9,F --ignore F821 .tmp_patch_validation tests/test_plot_settings_layout_integration.py`
- `-m ruff format --target-version py312 --check .tmp_patch_validation tests/test_plot_settings_layout_integration.py`
- `-m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_plot_settings_layout_integration.py`
- `-m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Temporary snippets contain only the modified padding block and layout-signature
method, seven edited locator blocks, two nested tick helpers, and the corrected
harness initializer. They are deleted before handoff. Full-file linting is limited to the
required undefined-variable check.

Final affected-path rerun:
`-m pytest -q -x tests/test_plot_settings_layout_integration.py tests/test_combined_colorbar_layout.py::test_combined_background_final_geometry`

Static checks passed on the final extracted regions and new test file. Owning
function docstrings and exact source/snippet matches were also checked. The
first minor-tick test attempt referenced an unavailable module alias; the test
now imports Matplotlib's ticker module directly.

Final result: **7 passed** in 203.31 seconds. These rerun the affected settings,
minor-locator, suggestion-apply, and combined display/export paths after the last
code edits. The earlier 16 passing cases also covered timeline preview refresh
and colorbar integration. One existing Matplotlib deprecation warning was emitted
by the layout-health draw path; no test failures remain. A subagent reviewed the
precise fix logic and found no concrete regression. Temporary validation files
were removed and their absence verified. `git diff --check` passed.

Commit message: Fixed Plot Settings padding, ticks, and layout invalidation.
