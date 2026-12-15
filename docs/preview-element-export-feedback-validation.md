# Preview element sync and export feedback validation (2026-12-15)

BUG FIX MODE. Arrows kept their old main-plot positions after preview edits, then snapped to the saved coordinates when clicked. Persistence succeeded; display artists were stale. The owning `_on_combined_plot_preview_elements_changed` callback contained only an empty-identifier guard. A pre-fix probe confirmed it left the preview changed flag false, so the existing preview-close handler skipped display synchronization.

The callback now records the edited plot, arms close-time synchronization and marks the elements layer dirty. The existing renderer applies both arrow endpoints from the shared store. Changes remain deferred until preview close, without per-motion main-plot repainting or data recomputation. Optional dirty-tracking failures cannot disarm close-time sync.

The export splash's controls existed, but the shared feedback helper processed only window events, excluding Tk idle widget redraws. Synchronous export kept those redraws queued. `_paint_loading_feedback` now accepts explicit `settle_idle=True` for `_update_operation_splash`, allowing controls to paint before the next operation phase. The default stays bounded and window-event-only for Matplotlib draw completion. Idle settlement can run pending idle callbacks; the explicit option belongs to operation-stage updates outside draw-completion hooks. Workflow timers are not pumped. Export remains synchronous: progress advances between stages and formats, rather than continuously during one render/write.

Production scope: `_on_combined_plot_preview_elements_changed`, `_paint_loading_feedback`, `_update_operation_splash`. The manual and generated HTML were updated. UI-only Rust exemption applies; compute and Python fallback paths are unchanged. No git/version actions were taken. Source BOM and CRLF were retained.

`tests/test_preview_element_sync.py` exercises real TkAgg/controller drag-release, the production close gate and display sync, changed display pixels without another click, persisted endpoints, unchanged axis limits, and export-sized Agg rendering. Whole-arrow, tail and head movements are covered. It checks empty notifications and optional dirty-tracker failure. The splash check exercises actual production stage/heartbeat/formatting helpers and real controls without yielding to a mainloop: idle redraws settle, labels/bar are mapped, progress updates, timers stay deferred, and terminal heartbeat cleanup succeeds.

Final result: **5 passed in 84.51s**, using standard Python 3.14 (81.56s module setup/compilation; each arrow case below one second). The two existing loading-paint isolation checks also passed in 1.05s. Earlier runs hit Tcl initialization errors before creating the second root on both interpreters. Tests now share one Tcl interpreter with separate toplevels, matching application ownership. An incomplete standalone splash host also lacked its production stage-label formatter; that helper was added. Behavior assertions were retained. The final run's 30-second diagnostic stack showed module compilation, and the run completed successfully.

Commands from repository PowerShell; `$patchFiles` contains the three extracted production definitions under `$env:TEMP/gl260_preview_sync_validation`:

- `.\.venv-314t\Scripts\python.exe scripts/update_codex_context.py --resume-brief`
- `.\.venv-314t\Scripts\python.exe -` (stdin pre-fix reproduction; patched syntax/docstring, extraction consistency and encoding checks)
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 $patchFiles tests/test_preview_element_sync.py`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check $patchFiles tests/test_preview_element_sync.py`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 $patchFiles tests/test_preview_element_sync.py`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- `python -m pytest -q tests/test_preview_element_sync.py -p no:cacheprovider --durations=3 --tb=short -o faulthandler_timeout=30`
- `python -m pytest -q tests/test_startup_release_restore.py -k 'loading_paint' -p no:cacheprovider`
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py`
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py --check`

All final checks passed. Modified functions/tests have docstrings and relevant inline comments. An initial formatting failure inside the modified operation-update definition was corrected within that definition; scoped checks passed afterward. No full-file lint was run except the required F821 check. No broad suite was run because the seven focused checks cover the changed paths and retained paint isolation. Temporary extracts and diagnostic screenshots were removed before handoff.

The loaded-workbook/multi-format export workflow remains unverified; tests use synthetic real figures and actual UI stages. Restart the app to load the fixes.

Suggested commit: `Fixed preview arrow synchronization and export splash painting.`
