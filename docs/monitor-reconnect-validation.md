# Monitor reconnect validation (2026-12-15)

BUG FIX MODE. The reported case was a normal-sized main window expanding across three screens and freezing when two external monitors were reconnected. Physical docking and the loaded workbook were not available for reproduction; the precise freeze stack remains unverified.

The owning display/window paths had no monitor-local window-manager maximum, restored already mapped roots only through the 750 ms topology poll, and reapplied global Tk/CTk scaling and fonts on every topology change. CTk's two global scaling setters each broadcast to registered widgets. Root Configure events also arrived for descendants and performed unnecessary root geometry queries.

Three production methods were updated in `GL-260 Data Analysis and Plotter.py`: `_remember_normal_geometry`, `_fit_display_window`, and `_adapt_display_layout`. Root-only Configure handling now uses the existing coalesced local fitter; visible normal/maximized windows maintain monitor-local maximum dimensions; unchanged min/max limits are not rewritten. Global scaling/fonts update only for DPI/zoom changes, and visible toolbar images refresh only when their effective scaling changes. Native monitor selection, user zoom, normal/maximized/minimized/hidden states, and export settings remain under their existing owners. This is a UI-only change; no Rust compute or Python fallback edits, version changes, or git actions were required.

A focused stdin Python probe executed the actual extracted methods, their unchanged Map dispatcher, and the native `_display_workarea` helper. On real Windows Tk, the helper returned `(0, 0, 1920, 1032)`. A three-monitor-width/two-monitor-height geometry request stayed inside those WM bounds; normal fitting then retained the existing safety margins. Maximized state was preserved. Hidden, minimized, destroyed, and visible dialog handling passed. Two thousand descendant Configure events scheduled nothing; two thousand root Configure signals queued exactly one fit (0.0241 seconds total dispatch). A real Configure binding settled without a feedback loop. A simulated topology-only change produced zero extra global scaling/font/toolbar updates, while root DPI, local toolbar DPI, and user zoom changes still triggered their appropriate updates. Scaling/font collaborators were spies, not full application widgets or a workbook render benchmark.

Patched definitions were extracted to `$env:TEMP/gl260_monitor_reconnect_validation`. Scope included the three modified methods and the directly adjacent unchanged `_on_display_window_map` dispatcher. The streamed extraction compiled the definitions and checked their docstrings. Source UTF-8 BOM and CRLF retention also passed.

Commands run from the repository in PowerShell:

- `.\.venv-314t\Scripts\python.exe scripts/update_codex_context.py --resume-brief`
- `$patchFiles = Get-ChildItem -LiteralPath (Join-Path $env:TEMP 'gl260_monitor_reconnect_validation') -Filter '*.py' | Select-Object -ExpandProperty FullName`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 $patchFiles`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check $patchFiles`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 $patchFiles`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- `.\.venv-314t\Scripts\python.exe -X gil=1 -` (focused Tk probe supplied through a PowerShell here-string)
- `.\.venv-314t\Scripts\python.exe -` (patched syntax/docstring and source encoding checks supplied on stdin)
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py`
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py --check`

All listed validation checks passed. No broad regression suite was run: changes are confined to UI window bounds and scaling dispatch, directly exercised above. Physical mixed-DPI reconnect behavior and full loaded-workbook responsiveness still require verification. Temporary patch extracts were removed before handoff.

Suggested commit message: `Fixed monitor reconnect window expansion and redundant scaling updates.`
