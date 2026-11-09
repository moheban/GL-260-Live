# Cycle timeline new-tab validation

Changed timeline preview close to apply captured manual legend locations after element-driven rebuilds, without layout repair or recapturing display locations over preview edits. Generated timeline tabs, previews and rebuilt exports allow local bottom-margin correction and bounded side-whitespace correction. Saved margins and embedded/report margin authority remain intact. Timeline Save As now shows progress and reports preparation errors. Combined behavior was not changed.

Five focused integration checks passed in 105.80 seconds. They wrote actual SVG-only and PNG/PDF/SVG files from the production timeline renderer, exercised both preview-close cases, and measured bottom/side whitespace correction without shrinking subplot height.

Command: `C:/Users/mmoheban/AppData/Local/Programs/Python/Python314/python.exe -m pytest -x -q --tb=short tests/test_cycle_timeline_tab_parity.py`, with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.

The original silent missing-SVG symptom was not reproduced. The writer produced SVG successfully; remaining preparation failures now have visible error reporting. Live Tk interaction and the exact user dataset were not verified. The older render harness needed its current production y-range helper supplied locally; assertions and production behavior were preserved. Initial free-threaded Python 3.14 validation stalled/crashed during application compilation; standard installed Python 3.14 passed.

Scoped checks all passed:

- `C:/Users/mmoheban/AppData/Local/Programs/Python/Python314/python.exe -` with AST syntax/docstring checks over patched regions and the two large owning timeline methods.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821,E501 .tmp_patch_validation tests/test_cycle_timeline_tab_parity.py`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_cycle_timeline_tab_parity.py`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_cycle_timeline_tab_parity.py`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Scope: authoritative-bottom helper, timeline horizontal-whitespace helper, timeline tab builder, generated export resolver, timeline preview close, shared Save As callback, export-builder signature/docstring/metadata assignment, preview routing, horizontal-health call block, and the new test file. F821 was excluded from snippets and checked on the complete entry file. E501 was excluded for inherited long comments in shared callback context. Final formatting synchronization preserved the AST, and full-entry F821 passed afterward.

Temporary validation snippets and exploratory probe files were removed. The snippet paths above record completed checks and are intentionally absent. Broader suites were omitted because targeted checks directly covered the changed lifecycle, geometry and writer paths. UI/rendering scope exempted Rust expansion and backend parity validation. No version or Git actions were taken.

Suggested commit: `Aligned timeline preview placement, whitespace correction, and export feedback.`


## Inside-legend whitespace correction (2026-11-09)

The lower-band health pass treated an inside timeline legend as an outside legend. Its reclaim path could rewrite the configured legend to a wide below-axis anchor. The owning layout manager also included the inside legend in figure-level x-label spacing. Timeline native axis labels now keep automatic axis placement; inside legends are excluded from figure-level lower-band spacing. Missing bottom legends no longer substitute the species legend. Generated tabs reclaim measured x-label/tick whitespace without changing saved profiles or inside legend locations/draggable state. Explicit wide/centered below-axis legend modes retain their reservation policy.

Validation scope: modified blocks in `layout_health_autofix` (role selection, inside-legend exclusion, reclaim eligibility and extent), `PlotLayoutManager.solve` (timeline label/legend routing), their docstrings, and the new parametrized renderer check `test_inside_or_hidden_legend_does_not_reserve_bottom_band`. Syntax was checked with `ast.parse` on extracted patched blocks; owning/new function docstrings were checked. Static commands:

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `ruff format --target-version py312 --check .tmp_patch_validation`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

All static checks passed. The initial focused renderer run exposed the manager's additional label feedback; the production manager was corrected before repeating validation. This is UI-only work; Rust expansion/parity checks are exempt. No version or Git actions were taken. Live Tk interaction and the exact user dataset remain unverified.

The native x-label gap repair also now uses `Axis.labelpad` in points. Its previous fractional Y-position adjustment was reset on draw because native axis label Y uses display coordinates, causing repeated margin growth. This additional modified block was included in the same scoped syntax/lint/format/import checks.

The general figure audit incorrectly reported x-label/tick conflicts for empty x-labels on the upper/twinned axes. Those false reports repeatedly padded the actual bottom label. The owning audit now requires visible x-label text before reporting a collision. Its conditional block and docstring were included in scoped validation. The final full timeline run before this last audit correction passed both real file-output cases, both preview-close cases, and the outside-legend reclaim case; final inside/hidden checks were rerun after correcting the audit.

The final integration correction remeasures the native x-label/tick band after collision repairs, then subtracts excess from the current measured subplot margin. Using pre-repair bounds with an already-modified baseline could over-reclaim space and clip the x-label. New remeasurement/baseline blocks passed scoped syntax/lint/format/import checks and whole-entry F821. All three inside/hidden cases passed repeated-solve checks against the final implementation in a retained renderer session before the final clean suite run.

Final clean result: **8 passed in 110.31 seconds** with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and `python -m pytest -x -q --tb=short tests/test_cycle_timeline_tab_parity.py` using standard installed Python 3.14. Covered actual SVG-only and PNG/PDF/SVG writes, preview-close transfer with/without element rebuilds, outside-legend reclaim, and repeated solves for upper-right, lower-left and hidden bottom legends. Broader suites were not run because these checks directly cover the affected rendering/lifecycle paths. Temporary snippet cleanup and absence verification completed.

Suggested commit: `Corrected timeline whitespace and preserved inside legend placement.`


## Timeline axis-label edge clearance (2026-11-09)

The timeline side-whitespace correction reused a helper that only widens axes and clamps negative edge whitespace to zero. It could not restore space when a label was already too close to the frame or clipped, including after canvas resize. It now measures signed y-label and tick extents from both subplots, adds margin to restore the existing 10-point edge clearance, and synchronizes layout-manager baselines so subsequent solves retain the correction. Bounded passes, bottom-whitespace behavior, saved settings, and draggable legend locations are preserved.

The unchanged-signature verification shortcut now checks generated-tab label-edge deficits. The probe measures these before its optional bottom-legend early return, allowing hidden legends to receive clipping repair. Edge deficits do not enter legend-overlap fallback logic.

Modified scope: `_layout_health_timeline_reclaim_horizontal_whitespace`; the edge-probe block, initial metric field and docstring in `_cycle_timeline_overlap_metrics`; the cached-verification conditional and docstring in `_run_cycle_timeline_layout_manager_verification`; three new renderer cases in `tests/test_cycle_timeline_tab_parity.py` (display/export resize cases and unchanged-signature verification without a legend). Scoped Python syntax and all modified/new function docstrings passed. Exact static commands, all passing:

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `ruff format --target-version py312 --check .tmp_patch_validation`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

The first two focused renderer cases passed before adding the cached-signature probe: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `python -m pytest -x -q --tb=short tests/test_cycle_timeline_tab_parity.py -k clipped_ylabels` (2 passed). These deliberately begin with clipped labels, resize the canvas, alternate which left label limits the margin, check both sides after another manager solve, and preserve legend location and dragging. The final complete targeted timeline suite includes the eight existing export/preview/whitespace cases and all three new edge-clearance cases.

UI-only change: Rust expansion/parity checks are exempt. No version or Git actions were taken. Live Tk behavior and the exact user dataset remain unverified.

Final clean result: **11 passed in 122.60 seconds** with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and `python -m pytest -x -q --tb=short tests/test_cycle_timeline_tab_parity.py` (standard installed Python 3.14). All final label-edge, resize, cached-verification, existing legend, bottom-whitespace, preview-transfer and actual file-export checks passed. Broader unrelated suites were omitted. Temporary snippets were deleted and absence verified.

Suggested commit: `Restored timeline axis-label edge clearance and checked cached layouts.`
