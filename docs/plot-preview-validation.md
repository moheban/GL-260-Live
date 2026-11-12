# Plot preview placement validation

Validated November 12, 2026 (BUG FIX MODE).

Timeline preview now captures placement from the open notebook tab. Shared legend transfer preserves axes/figure coordinates after automatic layout. Other ordinary, generated and wizard tabs expose preview with close-time synchronization. New Text elements default to center/center alignment and enabled shadow; saved styles remain unchanged.

## Commands and results

- `.\.venv-314t\Scripts\python.exe -m pytest -q --tb=short -x tests/test_plot_preview_positions.py tests/test_cycle_timeline_tab_parity.py`: **13 passed**. Covered legend round trips across sizes/DPI, real SVG output, timeline close synchronization, layout guards and PNG/PDF/SVG saving.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_plot_preview_positions.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe format --target-version py312 --check .tmp_patch_validation tests/test_plot_preview_positions.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_plot_preview_positions.py`: **passed**.
- `.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: **passed**.
- Python compile/AST checks on patched regions: **passed**, including function docstrings. Scope: new preview/legend helpers, preview-button callback, export placement block, timeline preview source/final placement blocks, timeline close placement block, default-style factory, modified SVG callback test, and new test code.
- Direct style factory check: Text uses center/center/shadow; Callout retains left/bottom/no-shadow: **passed**.
- Hidden Tk preview open/edit/close using production helpers: **passed** with annotation controller stubbed. Full interactive mouse dragging was not manually verified.

Temporary snippets were removed after validation. Broader regression testing was unnecessary for this UI-only change. No Rust rebuild, version change or Git operation was performed.

Suggested commit message: `Preserved plot placement across previews and exports and centered new text elements`
