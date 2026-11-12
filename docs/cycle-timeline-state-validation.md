# Cycle timeline state and export validation

Date: 2026-11-12. Mode: BUG FIX MODE. No version changes or Git actions.

The Advanced Speciation timeline remains the canonical plot. Completed legend
edits on the embedded display, detached display, or preview propagate to the
other visible figures. Shared Plot Elements mutations render on all surfaces
without moving the editing controller. Detached display initialization inherits
embedded placement instead of publishing its own layout correction.

Preview and both export entry points use one presentation builder. A matching
live preview is saved directly. Rebuilt presentations bypass export reflow, and
the actual detached-tab Save As writer skips its former final placement override.
Preview installation draws the shared presentation without solving layout again.

## Behavioral checks

Executed from the repository root:

```powershell
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_timeline_state_ownership.py tests/test_cycle_timeline_tab_parity.py tests/test_timeline_export_preview_layout.py
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_timeline_state_ownership.py -k preview_install
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_timeline_state_ownership.py -k elements_notify
```

The first command passed 23 checks, including real legend release callbacks on
all three surfaces, real Plot Elements edits/undo/deletion, and PNG/PDF/SVG writes
through the dedicated exporter and actual detached-tab Save As callback. Export
checks deliberately supplied stale detached-tab placement. Existing checks also
covered live-preview geometry, preview-close placement, and generated-tab layout.

The second command separately checks the final preview-installation change by
executing its production finalization call with the real canvas finalizer and
layout-solve observers. It passed (one selected check). The last command reruns
the element notification check after extending it to prove Trace Start filters
also update the actively edited figure, alongside the mirrored figures.
It passed (one selected check).

## Scoped static checks

The validation harness extracted only modified methods/callbacks into an OS
temporary `patched.py`. It syntax-compiled each extracted function with Python
`compile(block, method_name, "exec")`, checked its docstring with
`ast.get_docstring`, and ran these command arguments. `$patched` denotes that
temporary snippet's absolute path:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 $patched
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check $patched
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 $patched
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 tests/test_timeline_state_ownership.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check tests/test_timeline_state_ownership.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 tests/test_timeline_state_ownership.py
```

All final static checks passed. F821 ran on the entire entry file only; other
application linting and formatting checks used the extracted regions. New test
code also passed Python syntax compilation. Formatting was restricted to the
modified functions and new test file.

The extracted application scope comprised `_apply_display_settings_for_plot`,
`_mark_plot_elements_dirty`, `_mirror_cycle_timeline_elements`,
`_mirror_cycle_timeline_legends`, `_register_cycle_timeline_embedded_legend_sync`,
`_register_cycle_timeline_generated_tab_legend_tracking`,
`_register_cycle_timeline_preview_legend_tracking`,
`_on_cycle_timeline_preview_elements_changed`,
`_sync_cycle_timeline_generated_tab_from_persisted_state`,
`_close_cycle_timeline_plot_preview_window`,
`_open_cycle_timeline_plot_preview`, `_resolve_generated_profile_export_figure`,
`_resolve_cycle_timeline_export_plot_figure`,
`_build_cycle_timeline_presentation_figure`, `_export_cycle_timeline_plot`,
`_prepare_cycle_timeline_export_figure_for_save`, and the nested
`_save_selected_formats` callback. The restored layout-wizard method was also
checked after an unintended intermediate edit was corrected.

Every temporary patch-validation directory was removed using
`TemporaryDirectory` cleanup, including failed-check runs. Rust build and parity
checks were inapplicable because the changes affect UI state and Matplotlib
rendering only. The broader application suite and live desktop interaction were
not exercised; validation focused on the affected state and export paths.
