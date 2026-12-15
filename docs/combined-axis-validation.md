# Combined axis generalization ? validation

Date: 2026-09-15. Application version remains **v4.18.0**.

## Changes verified

- Either right axis accepts **None**; any existing dataset group can occupy the left axis.
- Multiple temperature traces render without pressure data. Existing y1/y3 and Z/Z2 companion grouping is retained unless a companion is explicitly assigned elsewhere.
- Shared preparation validates active groups, calculates their ranges, and suppresses pressure analysis and stale cycle overlays when pressure is absent from the plot.
- Separate axes of the same data family receive independent automatic ranges. Manual settings retain the existing semantic-family controls.
- Worker cache keys include axis/group selection. Refresh now retains the newly rebuilt figure cache rather than overwriting it with old state.
- Automatic reduced-axis layouts fit visible artists; custom profile margins remain explicit.
- Display, preview, synchronous export, and refresh share the selected-group behavior. Time samples remain unchanged.

## Results

| Check | Result |
| --- | --- |
| Two grouped temperatures, no pressure, display and export | Passed |
| One/two/three physical axes; either right slot disabled | Passed |
| Moving temperature and pressure between positions | Passed |
| Group labels, styles, gaps, and temperature limits | Passed |
| Missing group and all-invalid data guidance | Passed |
| Independent automatic temperature ranges | Passed |
| Single-axis generation entry without y1 | Passed |
| Warm figure reuse and subsequent topology switches | Passed |
| Derivative zero reference on the left axis | Passed |
| SVG and PDF artifact generation | Passed |
| Automatic single-axis X-tick clearance | Passed; image also inspected |
| 100,000-sample worker preparation and cache hit | Passed |
| Export preserved all 100,000 samples | Passed |
| Native and forced-Python decimation preserved gaps/endpoints | Passed |
| Patched-function syntax and docstring presence | Passed, 24 function/class regions |
| Patched-statement lint, format, import hygiene | Passed, 114 extracted blocks |
| Local-symbol checks on modified functions | Passed |
| Full-entry-file F821 check | Passed |

Representative measurements, not a statistical performance guarantee:

- Warm 100,000-sample temperature preparation: **4.4 ms**, display-cache hit.
- Matched synthetic legacy triple-axis figure build: **5.565 s before**, **5.572 s after**.
- The native decimator remained active (`rust_envelope`). A forced unavailable native result exercised the existing Python fallback and preserved all ten NaN gap samples.

The focused permanent regression is registered in Developer Tools as **Combined temperature-only grouped axes**. Existing grouped-pressure legend, optional-third-axis, exclusion-coordinate, native required-index wrapper, selector, and selected-plot dispatch regressions also passed.

## Validation scope and commands

`$validationRoot` was `C:/Users/mmoheban/AppData/Local/Temp/gl260_combined_ubu3iey5`. Its helper scripts and extracted snippets were temporary and were removed after validation. `$patchFiles` contained the extracted modified functions/classes listed in the extraction manifest.

Commands actually run (historical validation record):

- `.\.venv-314t\Scripts\python.exe "$validationRoot/check.py"` ? initial headless render and wrapper checks.
- `.\.venv-314t\Scripts\python.exe "$validationRoot/verify_more.py"` ? loaded the application once; ran focused regressions plus worker, reuse, and final export checks in that interpreter.
- `.\.venv-314t\Scripts\python.exe "$validationRoot/extract_fast.py"` ? extracted modified functions, compiled each snippet, and checked function docstring presence.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821,F706,F702,F704 --output-format concise "$validationRoot/blocks"`
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check "$validationRoot/blocks"`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 "$validationRoot/blocks"`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F --ignore F821 @patchFiles`
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Statement fragments lack their enclosing function/loop and external names, so fragment-only F706/F702/F704 and F821 were excluded. Complete modified-function syntax/local checks and the required whole-file F821 check covered those contextual concerns. No general full-file/repository lint or formatter was run.

Patched areas: axis-group resolution and validation; full figure construction; selector normalization, choices and zero-line state; Combined settings/help; generation/refresh entry gates; shared range preparation; worker snapshots/cache keys/decimation; synchronous export and report preflight; in-place refresh/cache bookkeeping; the two focused regression functions, and the new registry entry. Source UTF-8 BOM and CRLF line endings were preserved.

## Rust and limits

- `Get-Command cargo` resolved to `C:/Users/mmoheban/.cargo/bin/cargo.exe`.
- `Test-Path "$env:USERPROFILE/.cargo/bin/cargo.exe"` returned True.
- `cargo --version` returned `cargo 1.93.1 (083ac5135 2025-12-15)`.
- No Rust source/API change was required: the existing array-based decimation kernels accept the selected groups. Native extension checks and forced fallback checks ran; no Cargo rebuild or full Rust suite was necessary.
- Validation used synthetic data and headless Matplotlib figures. A live Tk session with the user's synthesis workbook was not exercised.
- The broad regression suite was not run. Two older checks were investigated without changing their production behavior: the generation-reuse fixture expects obsolete validation/callback hooks, and the standalone authoritative-bottom-margin check reports **expected 0.31, got 0.44** on the original code as well. The latter uses the unchanged layout manager. Focused generation, actual figure reuse, and reduced-axis geometry checks passed.

Suggested commit message: `Generalized Combined plotting to support optional axes and temperature-only traces.`


## Combined splash handoff and packing ? 2026-12-15

BUG FIX MODE; no version or git actions. UI/render orchestration only; Rust compute and Python fallback paths are unchanged (UI-only exemption).

The install path could request splash removal before the deferred display finalizer ran. Matplotlib also emits `draw_event` before TkAgg blits, and intermediate layout measurements emitted those same completion signals. Successful Combined clears now wait for an outer TkAgg draw to return, a non-stale active figure, and settled finalization, refresh and legend state. Failed renders retain their existing clear path. Intermediate Combined measurement events are isolated. The generic refresh solver no longer repeats the Combined-specific final verification.

Packing now measures moved legend and x-label transforms with the existing renderer, retaining raster passes for axes/tick updates. A controlled Agg comparison with three axes and 50,000 samples per trace preserved the exact subplot bottom (0.1544444444444445), with no unresolved packing issues:

| Packing measurement | Previous | Updated |
| --- | --- | --- |
| Full data redraws | 13 | 5 |
| Elapsed seconds | 1.0321 | 0.4264 |

These are single-run packing measurements, not full click-to-reveal benchmarks. The real workbook's under-30-second target and physical desktop responsiveness remain unverified. Successful reveals record elapsed overlay-to-paint milliseconds in `frame._combined_click_to_reveal_ms` and the plot debug log; initial selection/snapshot overhead preceding the overlay is not included.

Validation scope: `FigureCanvasTkAgg.draw`, `_finalize_combined_rendered_layout`, `_pack_combined_bottom_band`, `_finalize_matplotlib_canvas_layout`, `_clear_plot_loading_overlay`, `_schedule_combined_painted_reveal`, and `_finalize_combined_plot_display`, including nested callbacks. Patched syntax and docstring presence passed. Code outside these seven definitions was compared with the pre-edit snapshot and preserved, excluding blank lines.

Successful static/manual commands from the repository root (temporary extracts were removed after validation):

- `.\.venv-314t\Scripts\python.exe -X gil=1 .tmp_combined_extract.py` ? extracted patched definitions; compiled each and checked nested function docstrings.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m ruff check --target-version py312 --ignore F821 .tmp_combined_patch.py` ? patched lint.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m ruff format --target-version py312 --check .tmp_combined_patch.py` ? patched formatting.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m ruff check --target-version py312 --select E9,F401,F811 .tmp_combined_patch.py` ? patched import hygiene.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"` ? whole-entry undefined variables only.
- `.\.venv-314t\Scripts\python.exe -X gil=1 scripts/build_user_manual.py` and the same command with `--check` ? generated manual consistency.

Behavior commands:

- `.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q -s tests/test_combined_colorbar_layout.py tmp_combined_behavior.py -k 'packing_draw_budget or measurement_event_isolation' --durations=3` ? passed both checks: old/new packing geometry and draw/timing comparison; intermediate measurement callbacks blocked and subsequent presentation callback restored.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q -s tests/test_combined_colorbar_layout.py tmp_combined_behavior.py -k 'combined_background or existing_layout_contracts or real_tk_paint_barrier' --durations=3` ? passed all five checks: display/export final geometry, existing collision/layout contracts, and real Tk paint gating (deferred work, pre-blit events, adaptive hold, stale pixels, final reveal).

The temporary timing fixture initially omitted the production figure-level x-label metadata and measured the empty axes label instead. It was corrected to register the actual Combined-style label and main legend before comparing both implementations; production code and geometry expectations were not weakened.
