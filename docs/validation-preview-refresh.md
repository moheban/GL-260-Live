# Laptop preview and Combined refresh fixes

Validated December 17, 2026, in BUG FIX MODE. No version, Git, or Rust changes; these are UI rendering and lifecycle fixes.

## Causes and changes

- TkAgg previously converted a constrained preview viewport into fewer figure inches at unchanged monitor DPI. Export previews now retain their original page inches, fit their raster proportionally, and translate pointer coordinates for centered page padding. Combined opening geometry reserves the measured toolbar/control height before fitting the page. Ordinary display canvases retain their existing resize behavior.
- The running application's temperature colorbar status recorded `expected=True`, `created=False`, `error=AttributeError`; its figure had no colorbar axes or reflow metadata. Worker construction creates a plain Figure whose default base canvas lacks `get_renderer`. Colorbar creation now attaches Agg when the current canvas cannot measure decorations, preserving an existing renderer when present.
- Refresh completion's compact and fallback geometry signatures called `Axes.get_position()`, which applies aspect and invalidates painted figure state. They now read rendered axis bounds through the figure transform without changing artist state.

## Validation

An initial run of the existing Combined colorbar and completion files returned nine passes and one failure: the display builder lacked `temperature_colorbar_axes`. After the renderer fix, the affected display/export cases and the new worker-canvas and modified observer checks all passed:

```powershell
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_combined_colorbar_layout.py::test_colorbar_initializes_renderer_for_worker_figure tests/test_combined_colorbar_layout.py::test_combined_background_final_geometry tests/test_combined_render_completion.py::test_completed_figure_observers_preserve_paint
```

Result: four passed in 54.49 seconds. The worker-canvas check uses an actual Figure without pre-installing Agg. Observer checks assert that both production completion signatures leave the completed figure non-stale.

A separate direct check loaded the production TkAgg subclass and exercised real Tk canvases at 1100x850, 850x600, 640x480, and 1600x900 pixels. Page inches, proportional title sizing, page containment, centered pointer coordinates, DPI remapping, and ordinary display resizing passed.

Patched code was extracted to `.tmp_patch_validation` for syntax/docstring assertions and the following checks. Scope: the three new/modified canvas methods, ready-window geometry method, colorbar creation function, two completion signature methods, three preview constructor call blocks, and two changed test functions. Unmodified application initialization was excluded after correcting the extraction selection. Formatting changes were confined to modified functions; snippet-only separator spacing was normalized.

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
```

All final checks passed. Temporary validation snippets were removed before handoff. Broader tests were not repeated because focused checks cover the changed rendering paths. A fresh production run with the user's workbook, laptop display, and external-monitor transitions remains a manual acceptance step.

Suggested commit message: `Fixed laptop preview scaling, Combined refresh completion, and missing temperature colorbars.`
