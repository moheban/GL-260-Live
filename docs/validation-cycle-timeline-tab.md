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
