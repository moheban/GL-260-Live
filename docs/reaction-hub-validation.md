# Reaction Hub rebuild validation

## Cycle temperature persistence and limiting-reagent selection (2026-12-23)

BUG FIX MODE. The shared CTk combobox helper generated its selection event on the
outer frame, whereas CTk binds callbacks on its internal entry. Route that event
to the entry so selection callbacks persist state. Temperature-choice refresh now
honors the live variable and retains unavailable column preferences instead of
writing Default through the widget. Existing missing-series fallback is preserved.

Final Product Settings now exposes the active Reaction Hub template's consumed
species plus Auto (calculated), sharing the advanced selector's variable and
choices. Manual selection persists a startup preference and invalidates report
caches. Saved runs continue to retain their own existing designation field.
Reaction Hub interpretation honors the manual designation and separately labels
the calculated material-balance limiter. Freshness signatures include the actual
shared variable, covering profile/run restores as well as dropdown callbacks.
These are UI/state/report-label changes: Rust and Python calculations, uptake,
reaction extents, and yield are unchanged. No Rust rebuild, version or git action.

Validation used standard Python 3.14 because a free-threaded full-module import
and AST extraction were slow and were stopped. An initial environment experiment
using the free-threaded site-packages with standard Python failed on an unrelated
Playwright/greenlet plugin; the completed runs use standard Python's own packages.
A repeated-Tk initialization transient reported a missing menu.tcl before the ttk
case executed (the file was verified present, 40,215 bytes). The focused widget
tests now share one module-owned interpreter and release individual widgets.

Completed behavioral commands:

```powershell
& 'C:\Users\mmoheban\AppData\Local\Programs\Python\Python314\python.exe' -m pytest -q tests/test_cycle_product_settings.py
& 'C:\Users\mmoheban\AppData\Local\Programs\Python\Python314\python.exe' -m pytest -q tests/test_cycle_product_settings.py tests/test_reaction_hub.py::test_real_tk_workspace_and_sketch
```

The final focused run passed **3 tests in 65.05 seconds**: actual CTk selection
callback routing; native ttk fallback; unload/missing-column/reload persistence;
explicit Default and programmatic restoration; production Final Product Settings
construction; shared reactant choices; persistence/invalidation; manual and Auto
summary metadata; manual interpretation with calculated limiter retained; invalid
species reset. The existing real-Tk workspace/sketch integration passed in the
combined run (that run had three passes and the pre-test Tcl initialization failure
above). It exercised analysis, exports, template changes and saved setup behavior.
No broader suite was needed for these UI/state changes.

Scoped static commands (all passed):

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_cycle_product_settings.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_cycle_product_settings.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_cycle_product_settings.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
& 'C:\Users\mmoheban\AppData\Local\Programs\Python\Python314\python.exe' scripts/build_user_manual.py
& 'C:\Users\mmoheban\AppData\Local\Programs\Python\Python314\python.exe' scripts/build_user_manual.py --check
```

Nine extracted production regions were checked: `_ui_combobox` (including its
callback), `_refresh_cycle_temp_choices`, `_on_cycle_temp_selected`,
`_refresh_reaction_limiting_reagent_selector`,
`_on_reaction_limiting_reagent_selected`, startup preference initialization,
the added product-card controls, `ReactionHub.change_scope`, and
`ReactionHub.input_signature`. Syntax was checked with `compile(..., 'exec')`
on these extracted regions and the new test file; `ast.get_docstring` verified
modified/new functions. Statement-only extractions retained source indentation
inside synthetic class/method wrappers. Inline comments explain indirect event
routing and pending-column retention. Temporary extraction files were removed
before handoff. The Markdown manual and generated HTML were updated together.

Commit message: Fixed cycle temperature persistence and added limiting reagent selection.


## Gas-linked compressibility — December 23, 2026

Reaction Hub's reactor inspector now offers **Auto (selected gas)** and **Manual**
compressibility modes. New reactors use Auto. Previously saved reactors without a
mode restore as Manual with their original fixed Z; their numerical behavior is
preserved until the operator opts in. The manual override is retained when modes
are switched and survives saved-run/profile round trips.

Automatic mode matches the reaction definition's gas species formula (including
Unicode subscripts) to the existing application gas presets. It does not borrow
the unrelated Cycle Analysis gas selection. At each selected cycle endpoint it
converts pressure to absolute atm and temperature to kelvin, then solves the VDW
cubic in Z, selecting the largest real physical root (the low-density gas branch).
Only selected endpoints are solved. Inventory is evaluated as PV/(ZRT) separately
at the start and end. Audit rows retain the gas formula/model, a and b constants,
and both endpoint Z values. Gas/model changes invalidate cached results/export.

This is a pure-gas VDW estimate, not a mixture or phase-equilibrium calculation.
Unsupported gases and reactant-gas fractions other than 1 require Manual mode;
no automatic ideal-gas or wrong-gas substitution occurs. Known manual Z remains
supported. The manual and generated HTML guides document these assumptions.

The Rust inventory kernel accepts optional endpoint Z pairs and retains its
six-argument fixed-Z API. Python validates native results and falls back for old,
missing, failed or inconsistent kernels. Validation also uncovered and corrected
an existing bridge bug: compact cycle bounds were lists, but PyO3's tuple-pair API
requires tuples, so the former bridge silently used Python even with a healthy
kernel. Actual native execution is now asserted for both Z modes.

Toolchain preflight: `Get-Command cargo` resolved to
`C:\Users\mmoheban\.cargo\bin\cargo.exe`; that executable existed in the user Cargo
directory; `cargo --version` returned `cargo 1.93.1 (083ac5135 2025-12-15)`.
The repository validator pinned `stable-x86_64-pc-windows-gnu` and its rustup Cargo
executable, rebuilt/installed the extension into `.venv-314t`, and passed import
smoke checks. No toolchain or dependency installation was required.

Behavioral commands (repository root):

```powershell
.\.venv-314t\Scripts\python.exe -X gil=1 scripts/validate_rust_backend.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py -k 'selected_gas_z_model or endpoint_z_native or physical_balance_and_backend_failure or real_tk_workspace' --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py::test_real_tk_workspace_and_sketch --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py::test_endpoint_z_native_parity_and_compatibility --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py --check
```

Five focused cases passed after the bridge correction: independently generated
H2/CO inventories and EOS Z, gauge/C versus absolute/K conversion, legacy manual
Z, unsupported model/mixture rejection, source immutability, native endpoint-Z
parity, old/inconsistent/failed-kernel fallback, and the real Tk workflow. After
adding actual template switching, the affected GUI test passed again: CO switches
to H2 through the real template callback, invalidates the old analysis and yields
a different Z. The affected native check also covers retained fixed-Z execution.
Manual HTML generation/check passed. The live production workbook was not opened.

Static commands used only extracted modified functions, new defaults/imports and
the Rust inventory kernel (full-main F821 is the required exception):

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_gas_z_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_gas_z_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_gas_z_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 'GL-260 Data Analysis and Plotter.py'
rustfmt --edition 2024 --check .tmp_gas_z_validation/rust_inventory.rs
```

Patched syntax compilation, function/nested-function docstrings, lint, formatting,
import hygiene, main F821 and extracted Rust formatting were checked. Modified
Python functions: gas model selection, Z solving, inventory balance and reactor
analysis; reactor creation/inspector, analysis dispatch and cache signature; two
new focused test functions and the existing Tk test. Initial import-only extracts
reported unused imports without their usage; the corrected extracts include the
actual patched usage context. Temporary snippets were removed before handoff.
No version changes or Git actions were performed.

Suggested commit message: **Linked Reaction Hub compressibility to the selected reactant gas.**

## Cycle Analysis handoff correction — December 22, 2026

The Reaction Hub cycle picker and analysis share `_final_report_reactor_cycle_contexts`.
That resolver previously hardcoded `ignore_min_drop=False` for both segmentation
and metrics, while manual Cycle Analysis marker edits explicitly recompute with
`ignore_min_drop=True`. A manually accepted pressure drop below the configured
threshold could therefore appear in Cycle Analysis but disappear from the Hub,
producing the misleading instruction to identify cycles again.

The resolver now carries the current `_cycle_last_ignore_min_drop` policy into
segmentation, metric metadata, and its bounded cache signature. Changing policy
invalidates a cached empty result. Live active-trace markers and stored inactive
trace markers retain their existing independent boundaries. This also makes Final
Report cycle contexts consistent with the Cycle Analysis/Combined policy.
The existing Rust segmentation kernel already accepts this flag; the correction
is in Python orchestration and requires no Rust algorithm change or rebuild.

Focused coverage: `test_cycle_handoff_preserves_manual_drop_policy` exercises
Python-only execution, the installed native extension, and a failed native kernel.
It checks below-threshold manual cycles, cache invalidation in both directions,
live markers newer than persisted markers, independent pressure-trace endpoints,
and preservation of source marker state. Backend assertions confirm that the
native case actually uses Rust segmentation and that the other cases use Python.
No version or Git changes were performed.

Validation commands (repository root):

```powershell
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py -k 'cycle_handoff_preserves_manual_drop_policy or trace_scoped_cycles_keep_independent_endpoints' --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py -k cycle_handoff_preserves_manual_drop_policy --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py::test_real_tk_workspace_and_sketch --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_cycle_handoff_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_cycle_handoff_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_cycle_handoff_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 'GL-260 Data Analysis and Plotter.py'
```

The combined focused run passed four cases. After adding explicit backend-use
assertions, the affected three cases passed again. The existing real Tk workspace
test passed separately. Patched syntax compilation and function/nested-function
docstring inspection passed. Scoped Ruff lint, format and import hygiene checks
passed on extracts of the changed resolver assignment, cache-key entry and call
blocks, plus the new test. Full-main F821 passed. An initial extract included
unmodified dictionary formatting whose wrapping changed after dedenting; the
extract was narrowed to the changed cache-key entry and adjacent key. Temporary
validation files were deleted. No Cargo commands were needed: the existing Rust
kernel supports this parameter, and parity used the installed extension. The
user's running workbook/session was not directly inspected; acceptance requires
restarting the application and assigning its cycles again.

Suggested commit message: **Fixed Reaction Dashboard cycle handoff after manual marker edits.**

## 13C6 nitrobenzene hydrogenation addition — December 22, 2026

Added the read-only `nitrobenzene_13c6_to_aniline` template to the existing catalog. The balanced step consumes one mole of 13C6 nitrobenzene and three moles of hydrogen, producing one mole of 13C6 aniline and two moles of water. Labeled molar masses are 129.13513 and 99.15313 g/mol. Pd/C is excluded from consumed species; its optional supported-catalyst mass is recorded as a scalar in grams because no composite molar mass or Pd loading was supplied. No existing profile, default selection, application version or solver algorithm was changed.

The generic Rust core already accepts the new species and coefficient mapping; no native code expansion or rebuild was needed. `Get-Command cargo` resolved to `C:\Users\mmoheban\.cargo\bin\cargo.exe`, the user Cargo executable existed, and `cargo --version` returned `cargo 1.93.1 (083ac5135 2025-12-15)`. Standard Python had no installed extension; the project `.venv-314t` did. Direct calls to its installed `reaction_dashboard_core` passed zero, partial, complete and excess hydrogen cases, matching the Python test's completion, product mass, water and residual hydrogen balances.

Focused behavioral validation passed: `python -X utf8 -m pytest -q tests/test_reaction_hub.py -k "labeled_nitrobenzene or methyl_formate_stoichiometry" --disable-warnings --maxfail=1 --tb=short` (2 passed). After adding isolated-yield assertions, `python -X utf8 -m pytest -q tests/test_reaction_hub.py -k labeled_nitrobenzene --disable-warnings --maxfail=1 --tb=short` passed (1 passed). Tests cover registry/parser round-trip, labeled masses, catalyst exclusion, product/water/hydrogen inventories, completion, expected mass and isolated yield through Python and routed fallback paths.

Patched syntax and docstring inspection passed for the new definition, catalog function and focused test. Temporary `.tmp_hydrogenation_validation` extracts contained only the new definition, changed catalog registration block and new test. Commands run with `.\.venv-314t\Scripts\python.exe -m` were `ruff check --target-version py312 --ignore F821 .tmp_hydrogenation_validation`, `ruff format --target-version py312 --check .tmp_hydrogenation_validation`, and `ruff check --target-version py312 --select E9,F401,F811 .tmp_hydrogenation_validation`; all passed after formatting the new test. `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"` also passed. An initial catalog-function extraction included two pre-existing long lines; validation was narrowed to the changed registration block without changing those lines. Temporary validation artifacts were removed before handoff. Full GUI/workbook acceptance and unrelated suites were not run for this catalog-only addition.

Suggested commit message: **Added Pd/C hydrogenation of 13C6 nitrobenzene to Reaction Hub.**

Validated December 15, 2026. Repository work-mode label: BUG FIX MODE (default). No version changes or git actions were performed.

## Implementation and operating scope

- `reaction_hub.py` implements the native visual workspace, contextual charge and reactor inspectors, atom/bond sketch editor, visual multi-step definition editor, chart selection, named-run controls and plot/audit exports. The main application's builder mounts this workspace beside the retained advanced tools.
- `reaction_hub_model.py` owns physical endpoint balances, pressure/temperature unit normalization, cycle-assignment validation, reactor provenance and the separate catalytic methyl-formate definition. The original sodium-formate definition remains available.
- The primary Python entry routes the new source through its existing stoichiometric core, cycle metrics, profile restoration and generated plot pipeline. Forecasting now retains zero-progress cycles and withholds an estimate after a recent stall or decline.
- `rust_ext/src/lib.rs` adds `reaction_trace_inventory_core` to its exports and module registration. The wrapper marshals only selected endpoints, checks native/Python consistency and falls back on a missing, incompatible, failed or inconsistent optional kernel. Python-only mode remains supported.
- The user manual documents charge scope, units, drawing limitations, explicit cycle assignments, chemistry assumptions and exports; its generated HTML was refreshed.

All reactor uptake is applied to one reaction-wide charge inventory. Independent batches use separate named runs. Serial material transfers, manifold topology, leakage, dissolution, vapor-pressure changes and selectivity are not inferred. A fixed Z and reactant-gas fraction are operator inputs. Sketches annotate structures; they do not automatically validate chemistry or derive molecular formula, mass or stoichiometry.

## Behavioral evidence

The final focused checks used these commands (PowerShell, repository root):

```powershell
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py -k 'not real_tk' --disable-warnings --maxfail=1 --tb=short
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_reaction_hub.py::test_real_tk_workspace_and_sketch --disable-warnings --maxfail=1 --tb=short
```

- Four non-GUI checks passed; optional native-kernel parity was explicitly skipped because the installed extension predates the new kernel. The isolated application fixture selects supported Python-only mode, avoiding unrelated runtime toolchain probing; the optional native check imports the installed extension directly.
- The real Tk check passed against the production tab builder and renderer, with only unrelated application startup/settings services isolated. It exercised a physical reactor balance, changed headspace through actual entry widgets, automatic application of pending reactor edits, original/legacy profile restoration, stale-result invalidation, real atom/bond editing, a real visual-definition save callback, custom-template persistence and SVG plot output. It uses one Tk interpreter and captures only its own window.
- The physical checks cover thermal cooling at constant gas inventory, known ideal-gas loss, gauge/C versus absolute/K consistency, pooled independent reactor signals, source-payload immutability, rejection of duplicated overlapping signals, stale cycle IDs and inventory increases. Methyl-formate checks exercise the actual template parser and Python/fallback stoichiometric routing, including retained catalyst and methanol-based completion.
- A direct invocation of the production export dialog's bundle callback produced a seven-page metric PDF, one-row cycle CSV and setup/analysis JSON in a temporary directory. Page count, CSV row count and JSON completion value were checked. SVG output was exercised by the Tk test. PNG and standalone PDF use the same Matplotlib save path but were not separately exercised.
- A focused 2,000-cycle balance, overlap validation and endpoint audit completed in **0.0268 seconds** in Python-only mode. Interval validation sorts once per signal; it does not compare every pair. This is a synthetic calculation timing, not a full workbook/startup benchmark.

Strengthened integration checks found and corrected missing inspector defaults in partial reactor records. Earlier failures are not counted as successful evidence. The final checks above cover the corrected path.

## Scoped syntax, lint, formatting and imports

The three entirely new source files are wholly within patch scope. Fourteen extracted regions cover the main-entry patch: forecast, new workspace builder, built-in template tail, profile-reset block, input-label helper, template-refresh block, uptake-source branch, run invalidation/cycle selection/result fields, result-render hook, required-label change and advanced-builder signature rename. The unchanged advanced-builder body was not globally linted.

Python `compile` checked only extracted regions and new files. AST inspection verified docstrings on every new function and the modified production definitions, including the nested input-label helper. Non-obvious balance, overlap, compact native transfer, persistence, stale-state and UI routing blocks carry intent comments.

The temporary directory in these commands was removed after validation:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_reaction_hub_validation/main_blocks.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_reaction_hub_validation/main_blocks.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_reaction_hub_validation/main_blocks.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 reaction_hub.py reaction_hub_model.py tests/test_reaction_hub.py
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check reaction_hub.py reaction_hub_model.py tests/test_reaction_hub.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 reaction_hub.py reaction_hub_model.py tests/test_reaction_hub.py
rustfmt --edition 2024 --check .tmp_reaction_hub_validation/kernel.rs
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py --check
```

These checks passed. Undefined-variable checking was performed on the entire primary entry only as required; F821 was excluded from extracted, intentionally incomplete surrounding scopes. No other full-entry or repository-wide lint was run. Only generated extraction scaffolding indentation was normalized; production patch formatting was checked separately within the extracted regions.

## Native toolchain evidence and limitation

Preflight resolved Cargo to `C:\Users\mmoheban\.cargo\bin\cargo.exe` (an application), inspected the user `.cargo\bin` directory, and ran `cargo --version`, which returned `cargo 1.93.1 (083ac5135 2025-12-15)`. Rust sources alone were not taken as toolchain evidence.

The attempted build command was:

```powershell
$env:VIRTUAL_ENV = (Resolve-Path .venv-314t).Path
.\.venv-314t\Scripts\python.exe -m maturin develop --manifest-path rust_ext/Cargo.toml
```

It failed during dependency compilation because **MSVC `link.exe` was not found**. `Get-Command link.exe` did not resolve a linker. The checked Visual Studio installation locations exposed only the legacy `VB98` directory, and no usable VC Build Tools installation was found. No toolchain installation or repair was attempted. Cargo.lock was unchanged by the attempt.

The extracted Rust kernel passed `rustfmt` parsing/formatting. Compiled native execution of the new kernel remains unverified; the installed extension does not expose it. Python physical balances, Python-only application routing, rejection of incorrect native-shaped output, optional installed-extension detection and the UI/export integration checks were run instead.

## Remaining practical verification

Real production workbooks, independent reactor-specific boundary detection, physical multi-monitor/DPI changes, existing full Combined plot exports and device-specific appearance were not comprehensively exercised. The focused Tk check verified the new workspace at 1280 × 940; it does not constitute a complete application startup or workbook acceptance test. Broad unrelated regression suites were not run because the targeted physical, state, UI and export checks directly cover this rebuild.

Suggested commit message: **Rebuilt the Reaction Hub with visual chemistry setup and reactor analysis.**

## v5.0.0 multi-pressure assignment correction (December 15, 2026)

The cycle picker and reactor analysis previously consumed only `_cycle_last_transfer_payload`, the active pressure trace's shared transfer. They did not resolve the existing per-pressure marker contexts. Empty selections also produced the ambiguous "select unique imported cycles" message, and the status widget was below the reactor inspector, often outside the visible viewport.

`ReactionHub.cycle_payload` now reuses `_final_report_reactor_cycle_contexts`, including its bounded cache and existing native/Python segmentation and metrics paths. Both the picker and analysis use the same pressure-column mapping. Trace-local cycle IDs retain their own endpoints and source provenance; chronological output IDs are unique. Pressure changes clear saved selections, including legacy records. A legacy transfer can be used only for its active pressure trace. No new gas-balance math or native kernel was introduced.

Status stays above the scrolling workspace. Invalid charge opens the relevant material inspector; successful Analyze scrolls to the KPI/results section. Pressure/temperature popups request the longest trace-name width, and full selected names wrap below the fields. The main header, APP_VERSION, README and workflow manual were updated to v5.0.0; manual HTML was regenerated.

Final behavioral command:

```powershell
python -X utf8 -m pytest -q tests/test_reaction_hub.py --disable-warnings --maxfail=1 --tb=short
```

Result: **6 passed, 1 skipped in 29.45 seconds** on standard Python 3.14. The installed extension predates the optional inventory kernel, so direct native parity was skipped. Physical Python balances, failed-native fallback, duplicate/overlap rejection, repeated IDs with different per-trace endpoints, pressure-source guards, source immutability, profiles, stoichiometric routing and forecasts passed. The real Tk check invoked Analyze with missing charge and valid charge, verified persistent status/results navigation, selected the second pressure trace's distinct cycle list through the production popup, exercised the actual shared cycle resolver with different manual markers, and verified long selected temperature text and popup width. Initial full-module source compilation stalled on both free-threaded and standard interpreter attempts; redundant attempts were stopped. The completed cached standard-interpreter run above is the final acceptance evidence. A temporary diagnostic loader was also tried; it used the full compiled module cache (its source-filter branch did not execute), and its same focused suite passed in 29.63 seconds.

Patched-only AST extraction/dedenting, `compile(...)` and docstring inspection covered `_build`, `show_reactor`, `cycle_payload`, `assign_cycles`, `resolve_analysis`, `calculate`, `reveal_analysis`, `input_signature`, `analyze_reactors`, and the two affected test functions. The version/date/constant block was separately compiled and its values compared. The temporary directory contained only those extracted blocks. Final scoped checks:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_reaction_fix
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_reaction_fix
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_reaction_fix
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py --check
```

Syntax/docstrings, lint, formatting, import hygiene, whole-entry F821 and manual build/check passed. Temporary extraction artifacts were deleted and absence verified before handoff. Ruff was scoped to patched definitions except for the mandatory whole-entry F821 check.

Cargo preflight: `Get-Command cargo | Select-Object Source,CommandType`, `Test-Path "$env:USERPROFILE\.cargo\bin\cargo.exe"`, and `cargo --version` resolved the usable application `C:\Users\mmoheban\.cargo\bin\cargo.exe`, confirmed it exists, and returned Cargo 1.93.1. No Rust build/test was needed: this change routes trace-specific inputs through existing segmentation and inventory kernels while preserving the Python fallback. The earlier missing-MSVC-linker limitation and optional-kernel native parity limitation remain. Full production workbook acceptance and physical DPI behavior were not exercised. No git actions were performed.

Suggested commit message: **Fixed reactor-specific cycle assignment and trace visibility, and updated v5.0.0 documentation.**

## Independent reactor views and per-cycle uptake (December 15, 2026)

BUG FIX MODE. The balance already calculated independent vessel inventories but the UI exposed only the aggregate chemistry result. A shared bulk supply cylinder does not connect the reactor inventories. No gas-sharing model, version change or git action was introduced.

The View selector defaults to All reactors and distinguishes individual vessels by ordinal, name and pressure trace, with stable internal IDs. Reactor views use cached endpoint observations, retain trace-local cycle IDs and show uptake only. Reaction-wide chemistry, material inventories and forecasts remain in All reactors because separate vessel chemistry charges are not defined. Total and latest-cycle uptake appear together; the cycle table adds cycle uptake, source cycle and pressure trace, with horizontal scrolling. Switching scopes does not rerun the balance. Unsupported chemistry metric controls are disabled in reactor views. Generated reactor plot tabs use the selected uptake metric. Scoped PDF/CSV/JSON exports identify the view and retain the canonical audit separately in JSON. Setup edits invalidate cached views.

`analyze_reactors` now retains original cycle coordinates, labels, pressure trace, vessel identity and pressure rates in each existing endpoint observation. The inventory kernel and native/fallback routing are unchanged; no Rust expansion or Cargo build/test was necessary for this presentation/provenance change. The installed optional native kernel remains unavailable; Python physical balances and unhealthy-native fallback were exercised.

Behavioral commands:

```powershell
python -X utf8 -m pytest -q tests/test_reaction_hub.py --disable-warnings --maxfail=1 --tb=short
python -X utf8 -m pytest -q tests/test_reaction_hub.py::test_real_tk_workspace_and_sketch --disable-warnings --maxfail=1 --tb=short
```

The first development run passed 6 checks and skipped the absent optional kernel in 124.22 seconds, including initial module compilation. After extending plot/export coverage, the full run passed the five physical/model checks and skipped native parity; its UI check caught an omitted pair of required keyword arguments in the new test's generated-figure call. That test invocation was corrected. The final affected real-Tk check passed in 15.58 seconds. It verified independent totals, unequal cycle selections, repeated IDs, duplicate vessel names, scope changes without canonical-result mutation, original pressure provenance, disabled chemistry outputs, generated-plot values, actual scoped multipage PDF/CSV/JSON output, zero thermal-corrected uptake, removed-reactor scope reset, and the existing profile/sketch/stale-data workflow. The resulting 1280 by 940 workspace screenshot was visually inspected. Production workbooks, physical DPI behavior and broad unrelated regressions remain unverified.

Static scope: `ReactionHub.__init__`, `_build`, `clear_results`, `render_result`, `prepare_views`, `view_result`, `change_scope`, `available_metrics`, `plot_metric`, `export`, `reveal_analysis`; `analyze_reactors`; the modified Tk test; and only the added conditional block in the main generated-figure builder. Python AST extraction/dedenting, `compile(...)` and docstring inspection passed. All final extracted snippets compiled. Checks used temporary files only for those blocks:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_scope_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_scope_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_scope_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py --check
```

All passed after wrapping two new long explanation strings. The final test-only edit was re-extracted and passed the same three scoped Ruff checks using `.tmp_scope_validation/test_reaction_hub_test_real_tk_workspace_and_sketch.py`. Formatting was applied only to extracted patched functions and synchronized back to those functions. The main file received only its required whole-file F821 check, plus syntax/lint checks of its extracted patch. Temporary snippet artifacts were removed and absence checked before handoff. User manual Markdown and generated HTML were updated.

Suggested commit message: **Added independent reactor views and per-cycle uptake reporting.**

## Overlapping cycle formation correction (December 15, 2026)

BUG FIX MODE. The shared Python `_form_cycles` and Rust `cycle_segmentation_core` paired each peak with the next trough, allowing consecutive peaks to reuse that trough. The Reaction Hub correctly rejected the resulting overlapping consumption intervals. Both formation paths now preserve the first qualifying interval and skip peaks enclosed by an accepted interval. A peak whose drop fails the threshold does not reserve an interval. All selected markers remain available for display. Normal alternating markers, units, geometry, chemistry and the dashboard's duplicate-assignment protection are unchanged.

The Python native bridge rejects overlapping or reversed native intervals and invokes the existing Python fallback, keeping installations with an older compiled extension usable. This is an owning-path correction, not removal of the downstream validation. The saved workspace has distinct pressure traces and ordered manual markers; its exact live failing state was not captured, so full production-workbook acceptance remains unverified.

Focused commands:

```powershell
python -X utf8 -m pytest -q tests/test_reaction_hub.py -k 'cycle_pairing or physical_balance or multi_reactor or trace_scoped or native_inventory' --disable-warnings --maxfail=1 --tb=short
python -X utf8 -m pytest -q tests/test_reaction_hub.py::test_cycle_pairing_excludes_reused_troughs --disable-warnings --maxfail=1 --tb=short
```

The first command passed four tests and skipped the unavailable optional inventory kernel in 145.15 seconds, including application import. Checks cover exclusive pairing, threshold handling, pressure balance, source provenance, normal independent-reactor totals, duplicate rejection and old-native bridge rejection. The second command passed in 109.75 seconds and adds direct dispatcher coverage for fallback and preservation of redundant display markers.

Patched-only extraction covered `_form_cycles`, `_rust_cycle_segmentation_core`, and `test_cycle_pairing_excludes_reused_troughs`. Python `compile(...)` and docstring inspection passed. Final static commands:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_overlap_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_overlap_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_overlap_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
rustfmt --check --edition 2024 .tmp_overlap_validation/changed_pairing.rs
```

All passed. Rust formatting/parsing was limited to the changed pairing block; an initial full-function extraction exposed an unrelated existing compact-conditional formatting difference, which was left untouched. A slow whole-source AST extraction was stopped in favor of extracting only the patched functions. Temporary extracts are deleted before handoff.

Cargo preflight used `Get-Command cargo | Select-Object Source,CommandType`, `Test-Path "$env:USERPROFILE\.cargo\bin\cargo.exe"`, and `cargo --version`: usable application `C:\Users\mmoheban\.cargo\bin\cargo.exe`, present, Cargo 1.93.1. `cargo check --manifest-path rust_ext/Cargo.toml --offline` could not compile dependency build scripts because MSVC `link.exe` is missing; `Get-Command link.exe -ErrorAction SilentlyContinue | Select-Object Source` found no linker. Compiled Rust parity is therefore unverified. Python fallback and compatibility rejection were validated instead. No version or git actions were performed; broader UI/export checks were outside this cycle-formation change.

Suggested commit message: **Fixed overlapping cycle formation and fallback from older Rust extensions.**
