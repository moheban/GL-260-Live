# GL-260 User Manual (Canonical Source)

This file is the authoritative manual source for GL-260 user documentation.

- Source of truth: `docs/user-manual.md`
- Generated artifact: `docs/user-manual.html`
- Build command: `python scripts/build_user_manual.py`
- Validation command: `python scripts/build_user_manual.py --check`
- Browser smoke setup: `python -m playwright install chromium`
- Browser smoke test: `python -m pytest -q tests/test_docs_math_runtime_playwright.py`

Current release: `v4.15.14`

Analysis timeline pH terminology:
- `Equilibrium pH (Guidance)`: canonical displayed cycle/final pH from guidance/equilibrium target-state estimation.
- `Corrected pH`: measured-anchor calibrated pH overlay used for Analysis alignment diagnostics.
- `Reference pH`: planning/reference curve pH (cycle-index aligned or CO2-aligned).
- `Solver-context thermo pH`: runtime diagnostics-only developer context; not displayed in the user-facing Speciation Snapshot tile.
- `final_ph` / `final_pH`: compatibility aliases mapped to `equilibrium_ph` in timeline/report/export payloads.

---

## Table of Contents

1. [Manual Scope and Governance](#manual-scope-and-governance)
2. [Application Navigation Map](#application-navigation-map)
3. [Quickstart Workflow](#quickstart-workflow)
4. [Data Import and Sheet Selection Workflow](#data-import-and-sheet-selection-workflow)
5. [Column Mapping and Apply Workflow](#column-mapping-and-apply-workflow)
6. [Plot Settings Workflow](#plot-settings-workflow)
7. [Combined Triple-Axis Plot Workflow](#combined-triple-axis-plot-workflow)
8. [Plot Elements and Annotation Workflow](#plot-elements-and-annotation-workflow)
9. [Cycle Analysis Workflow (Automatic and Manual)](#cycle-analysis-workflow-automatic-and-manual)
10. [Plot and Cycle Export Workflows](#plot-and-cycle-export-workflows)
11. [Reaction Dashboard Workflow](#reaction-dashboard-workflow)
12. [Advanced Speciation and Equilibrium Workflows](#advanced-speciation-and-equilibrium-workflows)
13. [Calculation Overview](#calculation-overview)
14. [Compare Profiles Workflow](#compare-profiles-workflow)
15. [Ledger Workflow](#ledger-workflow)
16. [Final Report Workflow](#final-report-workflow)
17. [Profiles and Settings Persistence](#profiles-and-settings-persistence)
18. [Troubleshooting and Recovery Matrix](#troubleshooting-and-recovery-matrix)
19. [Advanced / Power User Appendix](#advanced--power-user-appendix)
20. [Screenshot Contract and Asset Index](#screenshot-contract-and-asset-index)

---

<a id="manual-scope-and-governance"></a>
## Manual Scope and Governance

### Purpose
Define the operating contract for this manual so future updates remain complete and consistent.

### Preconditions
- You are working in the GL-260 repository root.
- You can run Python from terminal.

### Inputs
- Current application behavior from `GL-260 Data Analysis and Plotter.py`.
- Release notes and UI changes from active development.

### Step-by-step actions
1. Update this Markdown file when any user-facing behavior, workflow, or UI control changes.
2. Run `python scripts/build_user_manual.py` to regenerate HTML.
3. Run `python scripts/build_user_manual.py --check` to confirm generated HTML is current.
4. Run `python -m pytest -q tests/test_docs_math_runtime_playwright.py` to verify browser math rendering contracts.
5. Ensure screenshot references resolve and correspond to current UI behavior.
6. Confirm `README.md` continues to point users to canonical docs in `docs/`.

### Expected outputs
- A synchronized pair: `docs/user-manual.md` and `docs/user-manual.html`.
- Accurate, searchable documentation for all major workflows.

### Common errors and recovery
- Error: `docs/user-manual.html` missing or stale.
  - Recovery: run the build command and re-run `--check`.
- Error: New feature exists in app but not documented.
  - Recovery: add/expand the relevant section and update changelog/release checklist.

### Related exports/artifacts
- `docs/user-manual.html`
- `RELEASE_CHECKLIST.md`

---

<a id="application-navigation-map"></a>
## Application Navigation Map

### Window resizing and monitor changes

UI zoom is a user preference, separate from Windows monitor scaling. The app
checks for display changes while running and fits the main window and open
dialogs within the available monitor work area after undocking. Newly opened
dialogs receive the same bounds check. Plot-tab toolbar groups wrap onto extra
rows when space is limited, and embedded plot previews follow their allocated
canvas size and current monitor DPI. Export DPI settings remain independent.
Use **View ? Optimize Layout for Current Display** to adjust your preferred zoom;
a previously saved zoom remains in effect when moving between monitors.

Opening a dialog fits only that window and leaves hidden windows hidden.
Restoring the minimized main window also checks its position against the current
monitor work area. Plot resize callbacks preserve the selected tab and leave
hidden canvases inactive while Windows rearranges the desktop after undocking.
Reconnecting monitors also maintains a single-monitor maximum window size and
coalesces main-window resize recovery. Monitor changes that leave DPI and zoom
unchanged do not reapply global scaling or fonts.
When a ready Plot Preview is open, Plot Elements targets that preview; the
editor stays above its owning plot window. An existing editor transfers to the
preview when it becomes ready. Closing or rebuilding a preview commits and
closes its editor before releasing the canvas. If no ready preview is available,
Plot Elements continues to edit the main plot.
Closing Combined Plot Preview applies committed element positions to the main
plot immediately, including both arrow endpoints; no extra selection is needed.
The export splash paints its message and progress bar before rendering or writing
files. Progress advances between export stages and selected file formats.

Combined Plot Preview removes its loading overlay after the final canvas-install
callback completes, revealing the finished plot at 100%. Reopening a ready
preview reveals it immediately; failed builds also dismiss the overlay.




### Purpose
Provide a high-level map of tabs, menus, and workflow order.

### Preconditions
- Application is launched and responsive.
- A dataset is available (Excel workbook or GL-260 CSV).

### Inputs
- Top menu: `File`, `View`, `Profiles`, `Tools`, `General Plotter`.
- Primary tabs: `Data`, `Columns`, `Plot Settings`, `Cycle Analysis`, `Reaction Dashboard`, `Compare`, `Ledger`, `Advanced Solubility`, `Final Report`.

### Step-by-step actions
1. Start in **Data** tab to load source files and choose sheet context.
2. Move to **Columns** tab to map traces and required fields.
3. Use **Plot Settings** to configure axes, ranges, legend behavior, and export defaults.
4. Open **Cycle Analysis** for marker detection, manual marker editing, and cycle metrics.
5. Use **Reaction Dashboard** for template-driven gas uptake, reaction completion, yield, and optional pH/equilibrium metrics.
6. Use **Advanced Solubility** for bicarbonate speciation/equilibrium workflows and cycle timeline analysis.
7. Use **Compare** to evaluate two profiles side-by-side.
8. Use **Ledger** to consolidate run-level metrics and export business-facing tables.
9. Use **Final Report** to compose and export PDF/PNG/HTML deliverables.

### Expected outputs
- Correct workflow progression from raw data to publication-ready report outputs.

### Common errors and recovery
- Error: Later tabs show missing data warnings.
  - Recovery: return to `Data` and `Columns`, then re-run **Apply Column Selection**.
- Error: Compare/Ledger values appear stale.
  - Recovery: refresh profile load and re-run cycle/speciation workflows before compare.

### Related exports/artifacts
- Generated plot-window exports (`PNG/JPEG/SVG`)
- Cycle timeline exports (`CSV/plot/table`)
- Compare CSV export
- Ledger CSV export
- Final Report (`PDF/PNG/HTML`)

![Application navigation map](assets/screenshots/01-application-navigation-map.png)
*Figure 1. Application-level navigation and workflow map.*

---

<a id="quickstart-workflow"></a>
## Quickstart Workflow

### Purpose
Give an end-to-end baseline path from input data to final report.

### Preconditions
- App launched from repository root using the intended environment.
- Input data file is accessible.

### Inputs
- Workbook (`.xlsx`) or GL-260 CSV.
- Optional saved profile for quick setup.

### Step-by-step actions
1. On **Data** tab, select source file and target sheet.
2. On **Columns** tab, map all required series and click **Apply Column Selection**.
3. On **Plot Settings** tab, configure ranges and legend behavior.
4. Generate core plots and the **Combined Triple-Axis** plot.
5. Open **Cycle Analysis** and run marker detection.
6. Manually adjust peaks/troughs if needed, then confirm cycle summary.
7. Open **Reaction Dashboard** when a non-bicarbonate reaction template should compute gas uptake, completion, yield, or optional pH/equilibrium metrics.
8. Open **Advanced Solubility** and send cycle payload for bicarbonate equilibrium analysis.
9. Optionally open **Compare** for profile-to-profile analysis.
10. Add/validate entries in **Ledger**.
11. Configure sections in **Final Report** and generate PDF/PNG/HTML output.

### Expected outputs
- Validated cycle metrics.
- Optional speciation/equilibrium outputs.
- Final report files suitable for review and distribution.

### Common errors and recovery
- Error: Combined/final report generation blocked.
  - Recovery: ensure columns were applied after latest data or mapping changes.
- Error: Cycle output inconsistent with expected behavior.
  - Recovery: re-run marker detection with adjusted smoothing/radius and review manual edits.

### Related exports/artifacts
- Combined plot artifacts
- Cycle metrics CSV
- Speciation CSV/JSON
- Final report export files

---

<a id="data-import-and-sheet-selection-workflow"></a>
## Data Import and Sheet Selection Workflow

### Purpose
Load source datasets and establish the active sheet/data context for downstream analysis.

### Preconditions
- Source file path is known.
- File format is either supported workbook or GL-260 CSV source.

### Inputs
- `File -> Open Excel...`
- `File -> Import GL-260 CSV...`
- `File -> Rescan File`
- Data tab sheet selector and import controls

### Step-by-step actions
1. Open **File -> Open Excel...** and choose workbook.
2. Confirm detected sheet list populates in Data tab.
3. Select target sheet from selector.
4. If source is CSV, choose **Import GL-260 CSV...**.
5. In CSV dialog:
   - Browse to CSV source.
   - Confirm parsed table preview.
   - Set output workbook/sheet naming.
   - Complete import and accept confirmation.
6. Click **Rescan File** when file content changes externally.
7. Confirm imported/selected sheet now contains expected headers and row counts.

CSV imports automatically use the available Rust parser and worksheet writer in
Auto/Rust backend mode. The native writer preserves unrelated workbook package
contents. Unsupported workbook features or unavailable native kernels use the
Python fallback; selecting Python-only mode also retains that path. Both writers
save to a temporary sibling file and validate it before replacing the destination.
An unsuccessful write or validation leaves the destination unchanged. Close the
workbook in Excel if replacement fails because the file is locked. Restart the
application after updating the Rust extension so the new kernels can load.

Loading imported worksheets also uses the available Rust reader automatically in
Auto/Rust backend mode, including **Load Selected Sheets** in multi-sheet mode.
Unsupported text formats and unavailable kernels fall back to the Python reader.
No additional activation step is needed after restarting the application.

### Expected outputs
- Active file path and sheet context are set.
- Data tab status confirms loaded dataset.

### Common errors and recovery
- Error: sheet list empty.
  - Recovery: verify workbook path and that file is not locked/corrupted.
- Error: CSV import fails parse.
  - Recovery: validate delimiter/header format and re-run import.
- Error: wrong sheet selected.
  - Recovery: switch sheet and re-apply column selection.

### Related exports/artifacts
- Imported workbook generated from CSV ingest flow.
- App state updated with active sheet metadata.

![Data import and sheet selection](assets/screenshots/02-data-import-sheet-selection.png)
*Figure 2. Data tab workflow with sheet selection and CSV import path.*

---

<a id="column-mapping-and-apply-workflow"></a>
## Column Mapping and Apply Workflow

### Purpose
Map source columns to plotted pressure, temperature, or derivative traces and commit mappings for plotting or analysis.

### Preconditions
- Dataset loaded and active sheet selected.
- Headers are visible and interpretable.

### Inputs
- Columns tab mapping controls.
- Required and optional series selectors.
- **Apply Column Selection** action.

### Step-by-step actions
1. Open **Columns** tab.
2. Map the elapsed-time X column and any trace groups needed for the plot. Pressure is only required for pressure/core and Cycle Analysis workflows.
3. In Multiple Sheets mode, choose **Stitched elapsed-time unit** on the Columns tab. Select **hours** to rebuild the stitched X series in hours; days, minutes, and seconds remain available.
4. Map optional channels (additional temperature or derivative traces).
5. Validate units and naming conventions for selected columns.
6. Click **Apply Column Selection**.
7. Wait for completion status (background apply paths may take noticeable time).
8. Confirm downstream tabs now recognize selected data series.

### Expected outputs
- Canonical column mappings persist into runtime state.
- Plot/Cycle/Speciation workflows are unlocked for current dataset.

### Common errors and recovery
- Error: apply fails due to invalid mapping.
  - Recovery: clear conflicting selections and remap required fields.
- Error: later workflows still report missing columns.
  - Recovery: re-open Columns and apply again after any sheet change.

### Related exports/artifacts
- Updated in-memory mapping state.
- Profile persistence payloads when saved.

![Column mapping and apply workflow](assets/screenshots/03-column-mapping-apply.png)
*Figure 3. Columns tab mapping and apply workflow.*

---

<a id="plot-settings-workflow"></a>
## Plot Settings Workflow

### Purpose
Control how plot figures render, including ranges, legends, fonts, cycle overlays, and export behavior.

### Preconditions
- Column selections applied successfully.
- Plot-ready dataset available.

### Inputs
- Plot Settings tab panels (axes, legends, cycle integration, rendering options, export DPI).
- Plot refresh/generation actions.

### Step-by-step actions
1. Open **Plot Settings** tab.
2. Configure x/y auto-range and manual range overrides where needed.
3. Set axis label text and label padding options.
4. Configure tick spacing and tick font size policies.
5. Tune legend placement and anchor controls.
6. Configure cycle integration options:
   - show/hide cycle markers on core plots
   - show/hide cycle legend
   - include/exclude moles info in legend
7. Configure rendering options:
   - **Enable y=0 line** to show/hide the dashed derivative-axis zero reference line in combined and pressure/derivative plots.
   - **Show cycle legends for all primary traces** when multiple Cycle Analysis Primary Y traces are available and each trace needs its own cycle summary legend.
8. Configure global export DPI and layout behavior.
9. Generate or refresh plots and validate expected visual output.

In the Combined Triple-Axis display, drag a cycle legend near any corner to
shrink or enlarge the whole box proportionally. The opposite corner stays fixed;
text, markers, and spacing scale together. Drag inside the box to move it. Each
trace's legend size is retained on refresh and export. Enable cycle legend
dragging and unlock its position first; snapped legends retain their fixed layout.

Auto Title templates support whole-number offsets on `{day_start}` and `{day_end}`:
write `[{day_end}+1]` to add one, or `[{day_start}-1]` to subtract one. Spaces
inside the brackets are optional. Offsets apply to the day number produced by
the selected day-count mode; they do not shift `{date_start}` or `{date_end}`.
For example, when `{day_end}` is 1 for December 22–23,
`{type} Day 1-[{day_end}+1] {date_start}-{date_end}` displays
`Reaction Day 1-2 12/22-12/23`. Use **Validate** in the template editor to check
the syntax, then **OK** to apply it. Preview and rendered/exported titles share
the same formatter. Existing placeholders, format specifications and escaped
braces keep their behavior; offsets may produce zero or negative day numbers.
Only bracketed day-placeholder addition/subtraction by a nonnegative integer is
supported; other bracketed text remains ordinary template text.

### Expected outputs
- Plot visuals match configured ranges/style/legend policies.
- Disabled traces in **Data Trace Settings** remain excluded from every generated plot, including all derivative traces.
- Export behavior aligns with display intent.

### Common errors and recovery
- Error: axis labels overlap or clip.
  - Recovery: adjust label pads, margins, or export padding values.
- Error: legend obscures data.
  - Recovery: re-anchor legend or enable centered/offset behavior.
- Error: stale plot rendering after setting change.
  - Recovery: trigger explicit refresh and verify full rebuild path where needed.

### Related exports/artifacts
- Core plot figures.
- Persisted plot settings in app settings/profile payloads.

![Plot settings overview](assets/screenshots/04-plot-settings-overview.png)
*Figure 4. Plot Settings tab controls for rendering and export behavior.*

---

<a id="combined-triple-axis-plot-workflow"></a>
## Combined Triple-Axis Plot Workflow

### Purpose
Build and tune a combined figure with one, two, or three Y axes against a shared X column. Temperature-only logs do not require pressure or derivative data. Pressure plots retain their optional cycle context.

### Temperature-only setup
1. On **Columns**, choose the elapsed-time column. It is the only required mapping for this workflow.
2. Add both temperature columns under either temperature trace group, or map one internal and one external temperature group.
3. In **Combined Triple-Axis Settings**, select the temperature group that contains the traces for **Inner Left Y Axis Dataset**, then choose **None** for both right axes.
4. Click **Apply Column Selection**, then generate the Combined plot. If a selected group has no numeric samples aligned with elapsed time, the app reports that before rendering; choose the populated temperature group or correct the mapping.

The optional **Primary Plot Trace** is used as the cycle-pressure input only when pressure analysis is needed. CSV Import still names pressure channels as reactor/manifold pressure because that identifies the logged signal; it does not make a pressure channel required for a Combined plot.

### Preconditions
- Data and columns are ready.
- Plot settings are configured.

### Inputs
- Combined triple-axis controls on Plot Settings tab.
- Combined plot generation/refresh actions.
- Axis assignment toggles and right/third-axis options.

### Step-by-step actions
1. Select desired dataset groups for the left, inner-right, and outer-right axes. Either right axis can be set to **None**; the left axis must select a group.
2. Enable or disable temperature and derivative axes as needed.
3. Configure derivative axis offset and axis label overrides.
4. Set combined legend behavior and cycle legend reference axis/corner.
5. Use **Enable y=0 line** to show or suppress the derivative zero reference line.
6. Generate **Figure 1+2: Combined Triple-Axis**.
7. Validate alignment of axis scales and readability of overlays.
8. Adjust layout margin profiles for display and export parity.
9. Rebuild and verify that cycle overlays and legends remain stable.

### Temperature-only example
1. Load the sheet containing your synthesis step and choose its elapsed-time column as **X**.
2. On the Columns tab, select both temperature columns in the temperature (**Z**) trace group and apply the column selection. Pressure (**y1**) and derivative (**y2**) can remain unselected.
3. In Combined settings, select **Z** for the left Y axis and **None** for both right Y axes.
4. Use temperature range/tick settings for this axis, and set individual trace labels and styles as usual.
5. Select **Combined** alone in plot generation, then generate the plot. Preview and export use the same assignments; exports retain full-resolution data.

The existing y1/y3 and Z/Z2 companion groups still share their selected axis unless you explicitly assign the companion to another axis. A group selected more than once is drawn only on its first assigned axis. Explicit **None** selections stay disabled. Existing temperature/derivative enable switches still control optional right axes; the left group always renders. Time values are used as selected, without additional alignment or stitching.

### Expected outputs
- A single combined plot with aligned X values, one to three Y axes, and a separate legend entry for each selected trace.

### Common errors and recovery
- Error: right/third axis not visible.
  - Recovery: confirm axis enable flags and dataset assignments.
- Error: cycle legend position drifts.
  - Recovery: reset legend position and apply configured reference axis/corner.
- Error: export layout differs from display.
  - Recovery: adjust export margins/label pads and validate with preview.

### Related exports/artifacts
- Combined plot PNG/JPEG/SVG exports.
- Final report combined plot pages.

![Combined triple-axis workflow](assets/screenshots/05-combined-triple-axis-workflow.png)
*Figure 5. Combined triple-axis controls and render workflow.*

---

<a id="plot-elements-and-annotation-workflow"></a>
**Left padding (%)** reserves a percentage of the complete figure width outside
the outermost left-axis label, tick text, and scientific-notation offset. It
applies to preview/display and exported or printed figures. Export padding in
points is added for export output. Increase Left padding to leave clearance for
your printer's nonprintable edge; layout-health whitespace recovery preserves
this requested space. Very large padding remains limited by the minimum usable
plot width.


## Plot Elements and Annotation Workflow

### Purpose
Add, edit, and persist visual annotations and overlays across plot workflows.

### Preconditions
- At least one plot is generated.
- Target plot tab is active.

### Inputs
- **Plot Elements...** dialogs from plot/compare/cycle preview contexts.
- Element list, style controls, placement controls, z-order controls.

### Step-by-step actions
1. Open plot element editor for target figure.
2. Add element type (line/text/shape/ring/other available element classes).
3. Set anchor coordinates and axis target.
4. Configure line width, style, fill, alpha, and layer order.
5. Apply edits and validate on live figure.
6. Repeat for multiple elements and verify no overlap conflicts.
7. Save profile/settings so element state persists.
8. Close editor and confirm refresh behavior matches final expected state.

### Expected outputs
- Target plot includes selected visual elements with persistent styling.

For Combined triple-axis plots, text, arrows, and callouts keep their vertical
placement relative to the plot height when the y-axis range changes. Their x
coordinates remain anchored to elapsed time. Existing data-coordinate elements
of these types are converted once using the previous preview or display range;
other element types and plots retain their existing coordinate behavior. Arrow
and callout endpoints can still be placed at the plot edge. Save settings or a
profile to retain the converted placement.

Fresh Combined generation starts its loading progress at the beginning. The
empty placeholder does not run final layout or report near-complete progress.
Layout measurement suppresses draw notifications while preserving editor and
legend callback registrations. The splash closes after final layout and paint.

### Common errors and recovery
- Error: element appears on wrong axis/context.
  - Recovery: update element axis target and anchor coordinates.
- Error: element not visible.
  - Recovery: adjust z-order, color contrast, and visibility toggles.
- Error: close editor loses pending edits.
  - Recovery: ensure apply action is used before close when live update is off.

### Related exports/artifacts
- Plot exports containing persisted annotations.
- Profile-scoped element definitions.

![Plot elements editor workflow](assets/screenshots/06-plot-elements-editor.png)
*Figure 6. Plot Elements editor and annotation lifecycle.*

---

<a id="cycle-analysis-workflow-automatic-and-manual"></a>
## Cycle Analysis Workflow (Automatic and Manual)

### Purpose
Detect cycles, compute cycle metrics/moles uptake, and support manual correction of markers.

### Preconditions
- Columns applied and cycle-relevant traces selected.
- Plot context available for marker visualization.

### Inputs
- Cycle Analysis tab controls:
  - detection thresholds
  - smoothing window
  - manual snap radius
  - auto refine radius
  - marker import/export tools

### Step-by-step actions
1. Open **Cycle Analysis** tab.
2. Start automatic detection.
3. Review detected peaks/troughs and segmentation.
4. If needed, switch to manual edit behavior:
   - add marker
   - remove marker
   - undo/redo marker changes
   - click an existing peak/trough marker to select it before using marker nudge controls
   - click **Place Exact Peak** or **Place Exact Trough**, then click the pressure trace to declare the nearest valid sample exactly as a marker; the one-shot mode exits after placement and is useful when a trace is still rising or falling
   - use `Shift + Left-click` for a snapped peak or `Shift + Right-click` for a snapped trough when local-extremum snapping is desired
5. Tune smoothing and snap/refine settings.
6. Re-run analysis and compare summary changes.
7. Validate cycle summary metrics and conversion/moles outputs.
8. Combined plots retain every selected Primary Y trace independently of the active Cycle Analysis trace. With cycle legends enabled, traces with identified peaks/troughs automatically receive separate cycle legends titled with their trace names. Each box includes Peak, Trough, Cycles, and Total ΔP for that trace; additional boxes initially stack along the same edge with a small gap. Existing calculated rows and optional moles summaries remain available. Use generated plot **Plot Settings...** to request legends for all Primary Y traces, including traces without saved markers.
9. Export markers (`JSON/CSV`) and cycle results (`CSV`) when required.
10. Push cycle payloads to Advanced Solubility workflows as needed.

### Expected outputs
- Reliable cycle segmentation with vetted peak/trough markers.
- Cycle summary text and per-cycle metrics ready for downstream workflows.

### Common errors and recovery
- Error: too many/too few cycles detected.
  - Recovery: adjust smoothing window and detection thresholds; verify selected trace.
- Error: manual edit snaps to incorrect point.
  - Recovery: increase/decrease manual snap radius and retry.
- Error: a cycle boundary must be marked before the trace reverses direction.
  - Recovery: click **Place Exact Peak** or **Place Exact Trough**, then click the intended sample; exact placement does not require an extremum. Press Escape to cancel the armed mode.
- Error: cycle summary missing conversion fields.
  - Recovery: confirm required conversion inputs/columns are mapped.

### Related exports/artifacts
- Marker exports (`JSON/CSV`)
- Cycle results CSV
- Cycle payloads consumed by Reaction Dashboard, Advanced Solubility, and Final Report

![Cycle analysis automatic and manual workflow](assets/screenshots/07-cycle-analysis-auto-manual.png)
*Figure 7. Cycle Analysis tab including auto-detect and manual marker editing.*

---

<a id="plot-and-cycle-export-workflows"></a>
## Plot and Cycle Export Workflows

### Purpose
Export reproducible plot and cycle artifacts for validation, reporting, and external review.

### Preconditions
- Relevant plot or cycle view already generated.

### Inputs
- Plot export controls (`PNG/JPEG/SVG`).
- Global export DPI setting.
- Cycle export controls (summary PNG, results CSV, marker JSON/CSV).

### Step-by-step actions
1. From target plot tab, open export controls and select formats.
2. Confirm output dimensions and DPI.
3. Export and verify files open correctly.
4. In Cycle Analysis, export:
   - marker set
   - cycle results table
   - summary image artifacts
5. For timeline workflows in Advanced Solubility, use dedicated timeline export controls.
6. Archive artifacts using run-specific naming convention.

### Expected outputs
- Complete set of reproducible visual and tabular artifacts.

### Common errors and recovery
- Error: export size mismatch.
  - Recovery: verify export DPI and plot dimension settings.
- Error: missing legend/annotation in export.
  - Recovery: re-generate plot and ensure overlays are enabled before export.
- Error: file write denied.
  - Recovery: choose writable destination and avoid locked/open files.

### Related exports/artifacts
- Plot file set (`PNG/JPEG/SVG`)
- Cycle summary and CSV exports

---

<a id="reaction-dashboard-workflow"></a>
## Reaction Dashboard Workflow

### Reaction workspace

The **Reaction workspace** page is the visual hub for reactions outside the dedicated carbonate and bicarbonate workflows. Its order is **Reaction scheme → Reactor setup → Reaction analysis**. The **Advanced tools / other sources** page retains the existing endpoint calibration, manual uptake, cylinder-loss, template JSON, Cycle PDF and generated-plot controls.

1. Apply pressure and temperature traces in **Columns** and run **Cycle Analysis** to establish peak/trough boundaries.
2. Select a saved reaction beside **Reaction scheme**, or choose **+ New reaction**. The visual editor supports reactants, reactant gas, products, catalysts and sequential steps. Select a molecular object to edit its name, formula, molar mass and signed step coefficient. Choose the measured gas, completion-basis reactant and main product explicitly. **Apply material** commits inspector edits to the draft; **Save definition** creates a new custom definition and preserves the original.
3. Use **Draw atom / bond structure…** to place atoms or condensed groups, connect selected atoms with single/double/triple bonds, drag atoms, erase atoms or undo. Saved sketches appear on the reaction scheme. This is a native sketch editor, not a ChemDraw/ChemDoodle integration or a chemical structure validator: molecular formula, molar mass and stoichiometry remain explicit operator inputs. Drawings never silently change those values.
4. Click a molecule in the workspace to enter its charge, or use **All amounts**. Material names and units identify every input. Amounts represent **one reaction-wide inventory**, including material distributed across multiple vessels. Independent batches should use separate named reaction runs. Serial transfers, gas manifolds and inter-vessel material balances are not inferred.
5. Choose **+ Add reactor**, then select its vessel silhouette. Enter vessel volume and liquid-plus-internals displacement in litres. Their difference is gas headspace; displacement must be less than vessel volume.
6. Assign the reactor's pressure and temperature traces from the applied **Columns** selections. Dropdowns expand to fit trace names; the full selected name also appears beneath each trace field. Specify pressure units and whether pressure is absolute or gauge; specify C, K or F for temperature. Gauge pressure uses the entered atmospheric pressure in atm. New reactors default to **Compressibility Z → Auto (selected gas)**: the reaction definition's reactant gas supplies the existing van der Waals preset, and Z is calculated independently at each cycle's starting and ending absolute pressure and temperature. The gas name/model appears beneath the fields. Saved reactors created before automatic Z retain **Manual** mode and their original fixed Z; select Auto explicitly to opt in. **Manual Z** remains available for a known correction, unsupported gas, or mixture. Automatic Z requires reactant-gas fraction 1 because no mixture equation of state is inferred. **Apply reactor** commits the values. The analysis audit records model constants and both endpoint Z values; automatic Z is a pure-gas van der Waals estimate, not a phase-equilibrium calculation.
7. Choose **Assign cycles...**. The popup identifies this reactor's pressure trace and lists only its cycles, using that trace's Cycle Analysis markers and detection settings. Select the intended rows and choose **Apply cycles**; repeat for each vessel. Cycle numbers can repeat on different traces without sharing endpoints. Changing a reactor's pressure trace requires assigning its cycles again. Overlapping intervals on the same pressure signal are rejected to prevent duplicate consumption. If no cycles appear, select that pressure trace in **Cycle Analysis** and identify its cycles first. Opening the popup commits pending reactor edits.
8. Choose **Analyze reaction**. Status and validation messages stay visible below the top controls. Missing or invalid charge opens the relevant material inputs. Successful analysis scrolls to the results. The hub reads applied trace arrays, including stitched-sheet separator rows, without changing the active Cycle Analysis trace or its markers. Each cycle uses its own endpoint temperatures. Missing selections, changed pressure mappings, stale IDs and invalid endpoints block analysis with a specific instruction.
9. Use **View** to choose **All reactors** or one vessel. Each reactor has an independent gas inventory, even when individually loaded from the same bulk cylinder; no gas connection or gas sharing is inferred. **All reactors** sums their uptake and retains the reaction-wide completion, estimated product and forecast. Individual views show uptake only, because separate chemistry charges are not defined. **Total uptake** and **Latest cycle uptake** appear together; the **Cycles** table lists each cycle's uptake in mol beside the running total, source cycle ID and pressure trace. For independently timed traces, the latest cycle means the latest completed event, not a synchronized cycle across vessels. Switching views uses cached results without recalculating balances. Product and completion are stoichiometric estimates. Leaks, dissolution, changing gas composition, vapor pressure, feed during an interval and side reactions are not separated by pressure data alone. The entered Z is constant rather than a fitted equation of state.
10. Choose **Cycle uptake** or **Cumulative uptake** with the metric controls. Individual vessel views also offer pressure uptake rate and pressure slope; chemistry metrics are disabled. **Export analysis…** saves the current chart as PNG, SVG or PDF, or writes the selected view's available metric plots to a multipage PDF plus cycle CSV and setup/analysis JSON. Chart titles and JSON identify the scope. The JSON also retains the whole-reaction audit separately. The bundle records reactor inputs, cycle endpoints, temperatures, pressures, uptake and backend provenance. Existing bundle files require overwrite confirmation. **Open plot tab** uses the application's existing preview and export pipeline; a reactor view opens its selected uptake metric, while All reactors retains the reaction dashboard plot.
11. **Save run** names the current workspace record. Save the application profile to retain named runs, reactor assignments, structures, entered amounts and calculation snapshots across sessions. Duplicate/archive controls remain available. Loading a legacy run starts with no reactor assignments rather than borrowing another run's vessels.

The cycle balance is the loss of reactant-gas inventory, `fraction × V / (R × Z) × (Pstart/Tstart − Pend/Tend)`, using absolute atm, litres and kelvin. It compares peak/trough endpoints rather than adding every downward fluctuation. This corrects apparent uptake caused by cooling at constant gas inventory. A pressure-rate chart uses endpoint pressure slope, not the fitted Cycle Analysis slope; an explicit time unit is required. PSI rates are unavailable for cycles pooled across multiple vessels because distinct-vessel pressure rates cannot be meaningfully summed.

Forecasts extrapolate observed completion progress. Recent stalled or declining progress withholds the forecast. Time estimates require a recognized time axis; cycle-only data produces cycle estimates. These are process-dependent extrapolations rather than validated kinetics or guarantees of reaching the nominal endpoint. Editing inputs clears estimates; source changes detected on returning to the workspace or attempting export require a fresh analysis.

### Worked definition: methyl formate

Select **Methyl formate · CO carbonylation** for methanol + carbon monoxide → methyl formate, with sodium methoxide as catalyst. Methanol charge sets the completion basis; catalyst is retained rather than consumed in the stoichiometric step. For example, 10 mol methanol and 2.5 mol attributed CO uptake give 25% estimated completion and 150.13 g estimated methyl formate, assuming the specified reaction and selectivity. Enter isolated product mass separately when available. The catalytic reaction basis is supported by the [published methanol carbonylation study](https://www.sciencedirect.com/science/article/abs/pii/S1381116911003207).

The historical **Sodium methoxide / CO to sodium formate** linked definition remains available for existing profiles. It has a different final product and charge model; select the separate methyl-formate definition when methyl formate is the intended endpoint.

### Retained advanced tools

The following controls and exports remain on **Advanced tools / other sources**.

### Purpose
Compute template-driven reaction gas uptake, linked-step completion, intermediate carryover, final yield, and optional pH/equilibrium estimates for reactions beyond the bicarbonate-specific Advanced Speciation engine.

### Preconditions
- Columns and Cycle Analysis are complete when using cycle-derived uptake.
- The **Reaction Dashboard** tab is visible in tab settings.
- `chempy` is installed when pH/equilibrium mode will be enabled.
- Optional Rust backend is healthy for accelerated compute; Python fallback remains available.

### Inputs
- Reaction Template selector:
  - built-in read-only templates
  - duplicated/custom editable templates
- Interactive Reaction Equation:
  - species tokens can be clicked to jump to related inputs
  - species without direct inputs select the matching species row
- Template editor sections:
  - species rows with formula, phase, role, molar mass, and initial moles
  - stoichiometric step JSON with negative consumed coefficients and positive produced coefficients
  - template JSON editor for full input-field, yield-basis, equilibrium, KPI, and plot definitions
- Uptake source selector:
  - **Imported Cycle Analysis payload**
  - **Reactor pressure delta**
  - **Cylinder mass loss**
  - **Manual gas mass / moles**
- Template-required condition fields are marked with `*` and include tooltips.
- Sodium methoxide / CO starter charge-basis fields:
  - sodium metal added, in grams
  - methanol charge, in grams
  - methanol water content, in ppm by mass
  - explicit NaOH charge, in grams
  - optional isolated sodium formate mass
- Optional **Enable pH/equilibrium engine** toggle.

### Step-by-step actions
1. Open **Reaction Dashboard**.
2. In **1. Reaction Map**, select a Reaction Template.
3. Click species in the interactive equation to jump to the inputs or species row that control that species.
4. For a built-in template, click **Duplicate Template** before editing chemistry-specific details.
5. In **2. Charge Basis and Conditions**, enter all required fields marked with `*`.
6. In **3. Gas Uptake**, select the uptake source:
   - use **Import from Cycle Analysis** after Cycle Analysis has produced uptake data
   - use pressure/mass/manual fields when source data is external to cycle markers
7. Enable pH/equilibrium mode only when the active template has equilibrium rows and the run needs pH output.
8. Click **Run Reaction Dashboard**.
9. Review **4. Results** for KPI tiles, charge-basis diagnostics, backend status, warnings, step extents, limiting species, final inventory, theoretical yield, actual yield, and completion.

In **Plot Settings > Final Product Settings**, use **Limiting reagent (Reaction Hub / cycle report)** to designate the limiting reactant for the active Reaction Hub template. The list contains its consumed species and **Auto (calculated)**. A manual designation is saved, shared with the advanced Reaction Hub selector, and reported as manual; the calculated material-balance limiter remains visible for reference. Selecting a designation clears previous results; run **Analyze** again before reviewing or exporting the report. This designation does not change measured uptake, calculated reaction extents, or yield.

The **Cycle Analysis > Cycle temperature column** selection is retained through refreshes and worksheet reloads. If a worksheet temporarily lacks the selected column, the preference remains visible and calculations use the existing default-temperature fallback until the column is available. Select **Default** explicitly to return to the default temperature.

10. Click **Export Cycle Report PDF** beside the Cycle focus controls to create a publication-quality Cycle report.
11. Select the calculated Cycle columns and dashboard KPI fields to include. **Cycle** remains mandatory; at least one additional Cycle field is required.
12. Choose whether to include the completion gauge, a compact **Combined Triple Axis** plot snapshot, and/or the full Combined Triple Axis export as the final PDF page. The snapshot requires an already-generated Combined Triple Axis plot and does not rerun plot or reaction calculations; the full page uses the established 11 x 8.5-inch Combined Triple Axis export renderer.
13. Select portrait or landscape orientation, choose the table font family/size, and configure automatic row heights plus the padding above and below cell text, then click **Export PDF**.
14. When a landscape layout needs multiple pages, review the landscape/portrait page estimates and optionally switch the current export to portrait.
15. Follow the export progress splash. It closes automatically after showing the saved path and page count; no confirmation click is required.
16. Click **Open Plot in New Tab** to send the dashboard plot to the generated plot-tab pipeline.
17. Use the generated plot tab controls for refresh, export, Plot Settings, Data Trace Settings, Plot Elements, and Plot Preview.

### Reaction Cycle PDF export
- The report contains every available Cycle row. KPI values and the completion gauge use the current **Latest** or **Cycle N** dashboard focus and label that focus in the report header.
- Each Cycle table Trend is evaluated from the fitted pressure-trace uptake rate available through that cycle, using every valid sample from the identified peak through trough. A recharge-shortened gas delta therefore does not by itself indicate slowing uptake, and a Latest-cycle slowdown is not copied backward onto earlier rows.
- The Cycle Report field chooser can optionally include the positive **Uptake Rate (PSI / x)** and signed **Pressure Slope (PSI / x)** columns. Both use the active Cycle Analysis x-axis unit; unavailable fits display `--`.
- The live Reaction Dashboard cycle table always shows both rate columns before export, using the same cached Cycle Analysis values as the Cycle Report.
- Cycle headers and every table value are centered. Long warning text wraps automatically, and every continuation page repeats the full Cycle table header and shows page numbers.
- The PDF uses vector text, table rules, KPI panels, and gauge artwork for clean printing and publication use. The table defaults to a 12-point Times-style serif font with a pale blue header and black grid rules; the font family and size (8–18 pt) can be changed for each report.
- KPI tiles use generous horizontal and vertical spacing. The optional completion gauge progresses from 0% at left to 100% at right and includes a needle at the focused completion value.
- Automatic row height is enabled by default. Each row follows its wrapped line count and uses 6 points of padding above and 6 points below the text; padding is adjustable from 0–24 points per side.
- The optional Combined Triple Axis snapshot is a compact first-page overview of the active cached plot, intended to show uptake-over-time context at a glance. When the gauge or snapshot is included, the visual stack uses the upper-right header whitespace and the snapshot does not reserve additional depth above the Cycle table.
- The optional full Combined Triple Axis page reuses the normal vector PDF export plot at 11 x 8.5 inches and appends it after all Cycle report pages. It can be selected independently of the compact snapshot. This appended page uses complete prepared traces instead of preview-decimated arrays, disables vector-path simplification, and uses at least 1200 DPI for any rasterized plot content.
- The selected serif face uses a glyph-safe fallback for chemical Unicode subscripts, preventing missing-character warnings and preserving formula notation in the PDF.
- First-use defaults include the key gas, completion, product, trend, forecast, yield, limiting-reagent, and pH fields; Warnings and diagnostic/backend fields remain available but start cleared.
- Field selections, gauge/snapshot/full-plot visibility, page orientation, font family, font size, automatic row height, row padding, and the last export folder are remembered for the next export. Obsolete saved field identifiers are ignored safely.

### Template manager usage
- Built-in templates are immutable. They provide stable defaults and can be restored by selecting the built-in row again.
- Custom templates are created by **Duplicate Template** or by editing the JSON payload and saving under a custom template id.
- A valid template must define:
  - at least one gas species
  - all stoichiometric species ids used by every reaction step
  - a yield-basis product species
  - molar masses for mass/yield calculations
- Use JSON editing for advanced template changes such as required input fields, pH/equilibrium equations, KPI labels, and default plots.

### Sodium methoxide / CO starter template
- The built-in starter template models two linked steps:
  1. Sodium methoxide + CO -> methyl formate.
  2. Methyl formate + NaOH -> sodium formate + methanol.
- The primary KPI is sodium formate final yield.
- Methyl formate is shown as an intermediate/carryover KPI.
- CO uptake can come from Cycle Analysis, pressure deltas, cylinder mass loss, or manual gas entry.
- Sodium methoxide is computed from sodium metal added to methanol.
- Methanol water content is treated as ppm by mass. Water consumes sodium first and produces generated NaOH 1:1.
- Hydrolysis NaOH availability is explicit NaOH plus generated NaOH from the sodium/water side reaction.
- Computed sodium methoxide, remaining methanol, and total NaOH feed the stoichiometric reaction core.

### pH/equilibrium behavior
- pH/equilibrium is optional per template and optional per run.
- When enabled, the dashboard lazily imports ChemPy and evaluates the template equilibrium rows.
- If ChemPy is unavailable, the template has invalid equilibrium rows, or the solve fails, pH is marked unavailable and warnings are shown.
- Uptake, extent, completion, inventory, and yield results still render when pH is unavailable.

### Expected outputs
- Gas uptake in moles and grams.
- Per-step stoichiometric extent and limiting species.
- Intermediate carryover and final species inventory.
- Theoretical final product yield.
- Actual yield percent when isolated product mass is entered.
- Completion percent based on the template yield basis.
- Optional pH/equilibrium summary.
- Generated Reaction Dashboard plot tab with existing plot-toolbar/export behavior.
- Publication-quality Reaction Cycle PDF with selectable columns, calculated KPI fields, and optional completion gauge.

### Common errors and recovery
- Error: Cycle Analysis source reports unavailable payload.
  - Recovery: run Cycle Analysis first, then click **Import from Cycle Analysis** again.
- Error: custom template is not saved.
  - Recovery: verify every species id used in step JSON exists in the species table and the yield product species id is valid.
- Error: pH unavailable.
  - Recovery: confirm `chempy` is installed and verify the template equilibrium equations and initial concentration rows.
- Error: yield is missing.
  - Recovery: provide molar mass for the yield species and ensure the linked stoichiometry produces that species.
- Error: Cycle report export says no Cycle rows are available.
  - Recovery: run Cycle Analysis, import its payload into Reaction Dashboard, and run the dashboard before exporting.

### Related exports/artifacts
- Generated Reaction Dashboard plot tab.
- Plot exports from the generated tab pipeline.
- Reaction Cycle Report PDF.
- Persisted custom templates in application settings.
- Cycle Analysis payloads used as gas-uptake source input.

---

<a id="advanced-speciation-and-equilibrium-workflows"></a>
## Advanced Speciation and Equilibrium Workflows

### Carbonate Mode monitoring hub (v4.19.0)

In either the Planning or Analysis workflow, enable **Carbonate Mode** when producing sodium carbonate from NaOH and CO₂. Carbonate equivalence follows **2 NaOH + CO₂ → Na₂CO₃ + H₂O**: one mole of CO₂ (and one carbonate carbon) for every two moles of NaOH, never a 1:1 NaOH:CO₂ conversion. Enter a target pH within **10.50–12.40** and, for Planning, optionally provide a manual CO₂ cycle dose. The primary forecast is the first descending pH crossing of the requested target; the guard point is 0.10 pH above that target and is the recommended stop-and-verify point. Carbonate equivalence remains a labelled chemistry reference rather than the primary stop target.

Planning uses **Total Vessel Volume (L)** minus liquid volume to derive headspace. When Manual CO₂ per cycle is blank, it calculates the CO₂ dose from separate high and trough absolute-pressure inventories using CO₂ Van der Waals constants; it does not apply the equation directly to ΔP. The report identifies any ideal-gas fallback. Total vessel volume must exceed liquid volume and pressure drop cannot exceed the high setpoint.

The carbonate operator plan reports full cycles allowed before the configurable guard point, then a maximum final partial CO₂ dose and pressure drop. Both target acceptance limits are configurable: bicarbonate default **<10%** and carbonate default **≥90%**. The endpoint displays the model-produced carbonate/bicarbonate result and marks whether both quality checks passed. Stop and verify pH at the guard before applying the partial dose. Compatible measured Analysis-run history remains a median/range comparison, and a missing trajectory crossing is reported explicitly rather than replaced with a stoichiometric endpoint.

The displayed stop threshold is a conservative **stop and verify** prompt above the entered target because CO₂ dosing lowers pH. It is decision support only: it does not operate equipment, replace a validated plant endpoint procedure, or guarantee product composition. Review the current pH and carbonate/bicarbonate trajectory before ending a batch.

### Partial endpoint charges and cylinder pressure decline

With **Carbonate Mode** enabled in Planning, the final timeline row uses the charge needed to reach the requested pH. The planner solves the selected pH model within that cycle, converts the dose to a charge pressure, and recalculates the delivered CO? from that pressure down to the trough. It then recomputes the ledger, cumulative uptake, and timeline pH using that dose. A fourth charge to 550 PSIg therefore uses the 550-to-trough inventory rather than repeating the uptake of the preceding full charges. Because this evaluates the model at the endpoint instead of interpolating between full cycles, the recommended pressure can differ from older forecasts.

For a cylinder whose available charge pressure declines, enter **Available charge pressures (PSIg)** in the Planning Carbonate Mode card. Provide one maximum per cycle, in order, such as `730, 715, 700, 685, 670` for a 15 PSIg decline. Values are available charge pressures, not pressure increments. Each listed charge is consumed down to 0 PSIg, independently of the configured high pressure and Pressure drop per cycle inputs. The final charge may be reduced to reach the target pH. Leave the list blank for constant-pressure charges, and clear manual CO? dosing when using a pressure list.

Planning uses recipe-compatible measured cycle temperatures from Analysis independently of pH-anchor calibration. A changed pH model or inferred vessel volume therefore does not silently force every charge back to ambient temperature. Temperatures are shifted by the change in starting temperature; charges beyond the observed sequence retain its last temperature. The current calibrated headspace and entered pressure list still determine each charge's gas inventory. The Planning summary identifies whether measured cycle temperatures or the configured temperature were used. With no compatible thermal history, Planning uses the configured temperature, so reaction heating remains unmodeled.

After a successful run, the text below the pressure list explicitly states **Last completed run USED your available charge pressures** and lists the full-charge setpoints plus the final cycle's available maximum. The final charge instruction separately shows the lower pressure needed at the endpoint. This summary describes the completed run; rerun Planning after changing the list.

Each full cycle uses its own pressure inventory. The final charge may be below that cycle's available maximum. If the list ends before the requested pH is reached, Planning retains only the supplied cycles and reports that more pressures are needed; it does not extrapolate the cylinder decline. The saved run and PDF retain the pressure schedule. These values are user-supplied planning assumptions, so update them as measured cylinder performance becomes available.

### Planning PDF report

After a sodium carbonate Planning scenario completes, select **Generate PDF Report** beside **Open Plot in New Tab**. The first page highlights the number of full charges, their pressure setpoint, the final partial-charge pressure, and the requested pH endpoint. Final pressure comes from the completed scenario's gas-inventory calculation; it is not calculated by multiplying full pressure by the partial-dose fraction.

Choose whether to include run inputs, the full-cycle forecast table, speciation, calculation details, and the forecast plot. Set portrait or landscape layout, font, font size, and row padding before saving. The plot page always uses landscape orientation, regardless of the orientation selected for the other report pages. The operating summary and run warnings are always included. Missing or inconsistent pressure instructions are explicitly marked unavailable; manual mass-dose scenarios report mass instructions instead.

The report captures the completed scenario when the export dialog opens. Later form edits do not change that report. Run Planning again to report revised inputs. The button is disabled while a new scenario is pending and is hidden in other workflows. Predictions retain the scenario's guard-point verification instructions and quality-check results.

### Analysis PDF report

After Analysis completes with real cycle data, select **Generate PDF Report** beside **Open Plot in New Tab**. The report uses the completed Analysis results and frozen run inputs. It includes a summary and run notes, with optional inputs, measured cycle tables, gas-uptake and calibration calculations, speciation, and plots. Measured pH anchors are explicitly distinguished from calculated and calibrated pH; raw uptake is retained alongside corrected uptake.

Use the same page, font, and spacing controls as Planning. Plot pages always remain landscape. Analysis and Planning retain separate report preferences. Later control edits do not change a completed report. Older saved results without frozen inputs can still be exported, but their missing input provenance is identified; rerun Analysis to capture those details. Imported pressures retain their recorded psi basis.

### Purpose
Perform chemistry-driven analyses including cycle-to-speciation projections, planning guidance, and equilibrium summaries.

### Preconditions
- Cycle analysis has completed or manual cycle payload is defined.
- Advanced Solubility tab is available and initialized.

### Inputs
- Advanced Solubility controls:
  - send cycle to solubility
  - cycle timeline options
  - analysis dashboard selectors
  - model mode and diagnostics controls
  - export actions (PNG/CSV/JSON/timeline artifacts)

### Step-by-step actions
1. Open **Advanced Solubility** tab.
2. Send cycle payload from Cycle Analysis.
3. Choose analysis mode/model settings for speciation/equilibrium workflow.
4. Run computation and inspect:
   - Analysis dashboard tiles
   - selected-cycle notes
   - dashboard metrics
   - cycle timeline visualization/table
5. For Analysis workflow measured-pH anchoring:
   - add one or more rows in `Measured pH Anchors` (`Cycle`, `Measured pH`)
   - keep rows aligned to detected cycle IDs
   - use `Clear Anchors` to reset the row editor when needed
   - use `Target pH Controls` directly below the anchor section to set the shared target-pH slider value
   - click **Run Analysis** with the relearn/global-learning options selected as needed
6. Use the sticky **Analysis Workflow Actions** bar (top of Advanced Speciation outputs) for:
   - **Import from Cycle Analysis**
   - **Run Analysis**
   - **Use Planning Assumptions** to explicitly copy the frozen Planning chemistry basis into editable Analysis fields; tab changes never copy values implicitly.
   - **Replay Plan on Real Cycles** to retain the original approved plan while replaying its chemistry against real pressure, uptake, consumption, duration, and temperature records. Missing real fields are visibly marked as Planning fallbacks.
   - **Refresh cycle data** (toggle)
   - **Relearn anchors** (toggle)
   - **Use learned anchors/history** (toggle)
   - **Use ML pH** (toggle)
   - editing `Cycle timeline plot title`
   - deterministic option semantics:
     - **Refresh cycle data** reapplies the imported cycle payload before solving.
     - **Relearn anchors** recalibrates/retrains from current measured pH anchors.
     - **Use learned anchors/history** includes compatible global anchors and prior history.
     - **Use ML pH** applies the guarded ML-corrected pH channel when available.
    - corrected pH is constrained to non-increasing cycle order so additional CO2 dosing cannot create an unrealistic upward pH reversal.
    - a completed Planning run is the immutable comparison baseline until Planning is run again. The cycle explorer compares **Planning baseline**, **real identified cycles**, and **replay on real conditions** by cycle number and cumulative CO2.
    - headline real-cycle pH uses measured, then calibrated, then calculated pH with its source shown. NaOH-Pitzer Analysis retains the finite NaOH/carbonate ledger for pH and carbon species while the batch remains basic; fixed-pCO2 carbonic-acid output is diagnostic only.
7. Verify anchored outputs:
   - measured pH marker appears on cycle timeline plot
   - equilibrium pH trajectory appears alongside corrected/planning trajectories
   - corrected per-cycle and cumulative CO2 uptake values appear next to original values
   - dashboard tile **Reaction Progress** uses corrected-primary completion/regime text and shows required CO2 context
   - dashboard tile **Completion Meter** shows adjacent pre-anchor and corrected completion gauges
   - dashboard tile **Speciation Snapshot** shows selected-cycle-aligned pH source lines and latest corrected speciation/required-CO2 context
   - Speciation Snapshot also surfaces anchor count/source usage, learning controls, and terminal-objective endpoint diagnostics
   - Speciation Snapshot does not display solver-context thermo pH; that line is shown in Runtime diagnostics only
   - dashboard tile **Target Gap & CO2 Needed** visualizes corrected cumulative uptake vs required total to the target pH slider value
   - dashboard tile **Forecast to Target** shows slowdown-aware remaining cycle/time forecast with confidence
   - **Warnings / Narrative / Math Context** now renders explicit context sections (`Primary`, `Forced`, `Reaction`, `Closed-System`, `Analysis Alignment`) with context-specific metrics to avoid forced-vs-primary conflicts
8. Edit `Cycle timeline plot title` (Planning/Analysis/Reprocessing shared field):
   - default format is `<Job Information> Reaction Simulation`
   - commits apply on `Enter` or when the input loses focus (`FocusOut`)
   - typing alone does not trigger full timeline refresh
9. Use the **Shared Output Workspace** editor controls when needed:
   - **Edit layout** enables panel drag/resize mode.
   - **Save as Global Default** persists layout for all profiles.
   - **Save as Profile Override** persists profile-scoped layout (enabled only with an active profile).
   - **Revert to Global** rehydrates current layout from global layer.
   - **Reset Current Layout Layer** resets profile layer (when active) or global layer (when no active profile).
10. Use timeline actions in two rows under **Selected-Cycle Notes And Export**:
   - interactive row: **Plot Preview**, **Open Plot in New Tab**, **Layout Manager...**, **Add Plot Elements...**, **Expand Timeline**
   - export/navigation row: **Export Timeline CSV**, **Export To Workbook**, **Export Timeline Plot**, **Export Timeline Table**, **Export Options...**, **Workbook Export Options...**, **Scroll to Latest**
11. Use **Open Plot in New Tab** to render cycle timeline in the main plot notebook with combined-style generated-tab controls (Refresh/Close/Plot Settings/Data Trace Settings/Plot Elements/Save As/Plot Preview/format toggles). Re-opening refreshes/reuses the same timeline tab.
   - In **Plot Settings...**, set optional `Cycle x-min` / `Cycle x-max` to limit the plotted cycle range; leave either field blank for automatic bounds.
   - Use **Center bottom legend below x-axis label (fixed)** to keep the bottom subplot legend centered below the shared x-axis label while the top legend remains draggable.
   - Use the top/bottom legend row and wrapping controls to match the combined triple-axis legend layout behavior without resetting Data Trace visibility.
   - The Advanced Speciation timeline retains the canonical plot state. The new-tab timeline is a synchronized display: completed legend and Plot Elements edits propagate between it, the embedded timeline, and an open Plot Preview without changing the active editing canvas. Preview close also commits final placement.
   - Plot Preview, **Export Timeline Plot**, and new-tab **Save As** use the same export-sized presentation. Export saves an open matching preview directly; with preview closed, it rebuilds the same presentation from canonical state. Detached-tab export does not apply a separate layout correction or overwrite canonical placement.
   - Every plot tab provides Plot Preview. Other tab types use the same shared Plot Elements store and copy preview legend placement back when preview closes; exports preserve the visible placement across canvas sizes and DPI settings.
   - New Text plot elements default to centered horizontal and vertical alignment with BBox Shadow enabled. Saved element styles are retained.
   - Use **Reset plot layout** to clear dragged legend/textbox placement and layout-manager overrides without changing axis ranges, title, trace styles, or legend visibility.
12. Use cycle selector tools to inspect cycle-specific behavior.
13. Export outputs:
   - summary PNG
   - CSV species table
   - JSON summary
   - timeline CSV/plot/table
14. Use **Send Dashboard Stats to Ledger** when values should be captured in ledger entries (corrected-primary uptake/yield are prefilled; raw baselines remain in notes).
15. In Analysis dashboard verify core tile coverage:
   - Analysis Overview / Mode Context
   - Key Results Summary
   - Target Gap & Forecast
   - Speciation / Equilibrium Breakdown
   - Inputs / Assumptions / Context
   - Warnings / Diagnostics
16. Optional detail tiles remain available through tile configuration (hidden by default) and include completion/forensics/comparison/visual detail surfaces.
17. The freeform shared output workspace includes panel-level regions:
   - **Analysis Dashboard**
   - **Cycle Comparison Explorer**
   - **Cycle Speciation Timeline Explorer**
   - **Selected-Cycle Notes And Export**
   - **Detailed Math Preview**
   - **KPI Status Strip**
   - **Residual And Quality Analytics**
   - **Distribution Diagnostics**
18. Dense analytics panel visibility is controlled by **Dense analytics scope**:
   - `analysis_only`: show dense analytics panels only while the Analysis workflow tab is active.
   - `all_workflows`: keep dense analytics panels visible in Planning and Reprocessing as well.

### Expected outputs
- Speciation/equilibrium summaries tied to cycle-level data.
- Timeline artifacts and dashboard metrics suitable for compare/report/ledger.
- Measured-pH anchor editor rows persist globally in `solubility_inputs` and restore on Analysis tab build/restart.
- The active sub-batch saves its last completed Analysis result and the transferred cycle payload. Restart restores this completed run without recomputing chemistry. Draft input or column edits do not discard it; a later completed Analysis run replaces the displayed result. Dataset/profile ownership still prevents results from crossing workspaces. Legacy cache-only records retain strict signature checks.
- Measured-pH anchored learning history and measured-anchor library persist in global settings stores and are reused across profiles when chemistry/model compatibility gates pass.

### v4.17.0 Release Note (Temperature Visualization Modes)
- Plot Settings now provides `axis`, `background`, and `linecolor` temperature visualization modes. `axis` remains the default and preserves existing v4.16.x figures.
- **Enable Temperature Axis** also controls temperature background shading, line colors, and their colorbar. Uncheck it to omit optional temperature visuals. An explicitly selected temperature dataset on the left axis remains the primary plotted quantity. In multi-sheet plots, temperature traces begin where measurements exist and retain gaps for sheets without temperature; background shading does not extrapolate into those gaps. External temperature can use the grouped temperature axis even when internal temperature is unselected.
- **Background** mode draws a subtle temperature color field behind the pressure trace; use it when temperature context matters more than an additional scale. **Line Color** mode colors the calculation pressure trace by temperature; use it when pressure/temperature correlation is the primary question.
- Configure `temperature_source` as `auto`, `z`, or `z2`; `auto` prefers external `z2` when available. Invalid or missing temperature data safely falls back to the legacy axis.
- `temperature_background` and `temperature_line` support colormap, opacity/linewidth, colorbar visibility, location, width, padding, and label. The Color scheme selectors offer `viridis`, `plasma`, `inferno`, `magma`, `cividis`, `turbo`, `coolwarm`, `hot`, `afmhot`, `copper`, `Blues`, `YlOrRd`, `YlGnBu`, `Greys`, `RdBu`, `RdYlBu`, and `Spectral`. Reversed variants (`_r`) are also available for the original seven schemes. For low-to-high temperature colors that run from blue to red, choose `RdYlBu_r` (blue through yellow to red) or `RdBu_r` (blue through white to red). The selection applies to both background shading and temperature-colored pressure traces. Use `viridis`, `cividis`, or `plasma` for quantitative interpretation; use diverging schemes such as `RdBu` when emphasizing a midpoint. The default remains `viridis`.
- **Custom temperature schemes:** Click **Customize?** beside either Color scheme selector. Give the scheme a name, click numbered swatches to choose 2?8 colors, and use the live gradient (low temperature on the left, high on the right) to check the result. **Add color**, **Remove last**, and **Reverse** adjust the stops. **Save and select** adds the named scheme to both selectors; selecting a custom scheme before reopening the editor lets you revise it or save a copy under another name. Replacing an existing name requires confirmation. **Cancel** discards the draft. Use the main **Save Settings** action to retain schemes across restarts. Custom schemes apply to both temperature backgrounds and line colors, including exports. Invalid or missing custom definitions fall back to the default palette.

- Colorbars use managed figure axes. The Layout Health Wizard discovers their bounds along with temperature images and LineCollections. Colorbar placement measures the plot scales and spines independently of titles and legends, so repeated layout checks and Apply to Settings rebuilds do not progressively compress the plot. Combined title centering uses the same independent scale geometry. For large datasets, Background mode uses a two-row vectorized image and Line Color mode uses one vectorized collection, avoiding one artist per sample.

Example configuration:
```python
temperature_visualization = "axis"       # legacy detached temperature axis
temperature_visualization = "background" # temperature color context behind pressure
temperature_visualization = "linecolor"  # calculation pressure trace colored by temperature
```

### v4.15.14 Release Note (Layout Health and Main Legend Controls)
- Main combined legends now auto-fit no-wrap layouts by keeping labels unwrapped when one row fits and falling back to bounded rows only when needed to avoid clipping.
- Combined plot display text follows the current Tk display scaling, including monitor changes. Configured font sizes remain in points; preview/export sizing stays independent. Final layout packs the title and suptitle with measured gaps and aligns both to the visible plot envelope, removing excess heading whitespace after resizing.
- Plot-element arrows remain attached to their saved data values when data or axis ranges change. Their shafts are clipped to the plot viewport, so an out-of-range arrow cannot cross the headings. Elements outside the current range reappear when that range includes their coordinates.
- Loading feedback paints window events without running nested idle draw callbacks, allowing the final Combined splash completion to return to the main UI event loop. The Combined splash remains visible until the final canvas has been painted and queued layout/legend work has finished; measurement draws cannot dismiss it. Final packing reuses measured text/legend transforms to avoid unnecessary full-data redraws.
- Layout Health Wizard checks now audit visible axes, titles, labels, tick labels, legends, and plot text for overlap, clipping, excessive spacing, and wasted whitespace across live plots, generated tabs, and Plot Preview windows.
- The Advanced Speciation & Equilibrium Engine Analysis workflow Cycle Speciation Timeline includes Layout Health Wizard coverage from the embedded plot, generated tab, and preview/export surfaces.
- Layout-health corrections can adjust the visible figure immediately while saved display/export layout changes remain explicit review/apply actions.

### v4.15.13 Release Note (Multi-Sheet Stitched Date/Time Auto-Apply)
- Multiple Sheets mode now seeds the active single sheet when no included sheets are selected.
- The app auto-detects the Date & Time column from Columns state or worksheet headers, creates the stitched Date & Time and elapsed-time X columns, and applies them before first column selection.
- Stitch readiness is cached so repeated mode toggles and sheet-list edits avoid redundant workbook reads when stitch inputs are unchanged.

### v4.15.12 Release Note (Layout Health Wizard)
- **Open Layout Health Wizard** is available from Developer Tools -> Runtime / Advanced, generated plot tabs, Combined Plot Preview, and Cycle Timeline Plot Preview.
- The wizard checks the active/previewed figure, reports detected layout issues and auto-fix activity, and lets you preview layout-health threshold tweaks before applying them.
- For combined triple-axis plots, measured layout suggestions are persisted only after explicit **Apply to Settings** approval.

### v4.15.11 Release Note (Multi-Reactor Final Report)
- Final Report detects multiple active Primary Y reactor traces and repeats the Cycle Analysis Plot, Cycle Analysis Summary, and Cycle Statistics Table for each usable reactor trace.
- Repeated cycle report pages/tables are titled with the respective reactor trace label.
- Speciation timeline, pH guidance, planner narrative, key metrics, and solubility sections remain profile-level unless trace-specific data is available.
- The interactive HTML Final Report viewer includes current-profile reactor cycle groups and shows a reactor selector when multiple reactor traces are present.

### v4.15.10 Release Note (Plot Settings, Trace Visibility, and Multi-Trace Cycle Legends)
- **Enable y=0 line** is available again in generated plot **Plot Settings...** for combined and pressure/derivative plots.
- The y=0 control applies consistently to combined triple-axis derivative reference lines and core Figure 2 display/export renders.
- Data Trace Settings now guarantees that disabled traces are not plotted, including first and additional derivative traces such as `y2` and `y2_2`.
- When multiple Cycle Analysis Primary Y traces are loaded, Plot Settings can show **Show cycle legends for all primary traces**.
- The multi-trace cycle legend option is off by default. Combined plots still automatically show named cycle legends for Primary Y traces with identified markers when cycle legends are enabled. This uses each trace's full-resolution data and its own saved markers, regardless of the active calculation trace.
- When enabled, each loaded Primary Y trace gets its own trace-labeled cycle summary legend.

### v4.15.9 Release Note (CSV Import Multi-Trace Channel Names)
- CSV Import now supports multiple Reactor Pressure, Manifold Pressure, External Reactor Temperature, and Internal Reactor Temperature mappings in one import.
- Graphtec channel metadata before the `Data` section is parsed so dropdowns can show readable labels such as `CH7 - Formate 1 (PSI)` instead of raw channel IDs alone.
- Imported workbook headers remain compatible with existing GL-260 workflows; roles use numbered output columns only when multiple traces are mapped.
- Grouped Columns trace legend labels are seeded from CSV signal names so plots and Data Trace Settings can show labels such as `Formate 1` and `Cylinder 2 EXT TEMP`.
- Cycle Analysis temperature selection remains explicit: imported temperature traces become selectable columns, but changing the calculation pressure trace does not silently switch the temperature source.

### v4.15.8 Release Note (Reaction Dashboard Visual Workflow + Charge Basis)
- Reaction Dashboard is organized into a numbered workflow: Reaction Map, Charge Basis and Conditions, Gas Uptake, and Results.
- The Reaction Equation is interactive; clicking a species jumps to its related input field or species row.
- Required Reaction Dashboard fields are marked with `*` and include tooltips on labels and inputs.
- The sodium methoxide / CO starter template now calculates sodium methoxide from sodium metal added to methanol, using methanol water ppm by mass to consume sodium before NaOMe formation.
- Generated NaOH from sodium/water reaction is added to explicit NaOH for hydrolysis availability.
- Added Rust/Python parity coverage for the charge-basis kernel and preserved Python fallback behavior.

### v4.15.7 Release Note (Reaction Dashboard + Template-Driven Reaction Metrics)
- Added a top-level **Reaction Dashboard** tab after Cycle Analysis.
- Added reusable Reaction Templates for species, stoichiometric steps, gas species, required inputs, yield basis, optional pH/equilibrium rows, KPI labels, and default plots.
- Added the first built-in template for sodium methoxide / CO carbonylation to methyl formate followed by hydrolysis to sodium formate.
- Added uptake source modes for imported Cycle Analysis payloads, reactor pressure deltas, cylinder mass loss, and manual gas mass/moles.
- Added optional ChemPy pH/equilibrium support that fails independently from uptake/yield calculations.
- Added Rust-backed reaction kernels with Python fallback for gas uptake, extent, completion, carryover, and yield metrics.
- Registered Reaction Dashboard plots with the generated new-tab plot pipeline.

### v4.15.6 Release Note (Multi-Reactor Trace Import + Downstream Integration)
- CSV Import now supports multiple Reactor Pressure mappings in one import. In `v4.15.9+`, this repeatable mapping model also covers Manifold Pressure, External Reactor Temperature, and Internal Reactor Temperature.
- Single-reactor imports keep the legacy `Reactor Pressure (PSI)` and derivative output names; multi-reactor imports use numbered pressure labels and source-qualified derivative labels.
- Derivative, smoothed derivative, and moving-average derivative columns are generated for every imported reactor pressure trace and mapped manifold pressure trace.
- Columns, combined/core plot legends, and Data Trace Settings label duplicate reactor traces with role and ordinal text so two `Primary Y (Reactor, PSI)` traces remain easy to distinguish.
- Imported multi-reactor workbooks seed grouped Columns mappings immediately so downstream plotting/settings workflows can access the extra traces before the first render.

### v4.15.5 Release Note (Cycle Timeline Legend + Multi-Trace Columns)
- Cycle Timeline centered bottom legends now re-apply their below-x-axis-label placement after final notebook, new-tab, Plot Preview, and export layout passes.
- The Columns tab now supports ordered multi-trace groups for pressure, derivative, and temperature roles.
- A Calculation trace selector identifies the single pressure trace used for cycle detection, Estimated Consumption, and downstream chemistry calculations while additional traces remain plotted overlays.
- Combined/core plot rendering and auto-range calculations include all selected grouped traces.

### v4.15.4 Release Note (Cycle Timeline Layout Fixes)
- Fixed measured-anchor corrected-state textbox drag persistence so refreshes keep the manually placed text box instead of snapping back to the auto marker offset.
- Prevented Plot Elements drag handles from expanding Cycle Timeline x-axis bounds and adding blank cycles to the right.
- Added Cycle Timeline `Plot Settings...` controls for `Cycle x-min` and `Cycle x-max`.
- Added a fixed centered bottom-legend mode below the x-axis label while preserving top legend drag behavior.
- Added **Reset plot layout** as a layout-only recovery action for legend/textbox placement and layout-manager overrides.

### v4.15.3 Release Note (Cycle Timeline New-Tab Editing Sync + Styling Controls)
- Added persistent edit back-propagation from **Cycle Timeline (new tab)** to the Advanced Speciation in-tab timeline output for:
  - `Plot Settings...`
  - `Data Trace Settings...`
  - `Plot Elements...`
- Added generated timeline top/bottom legend drag tracking so legend drag-release positions in the new tab update the Advanced Speciation timeline display.
- Converted measured-anchor corrected-state overlay text from a hardcoded annotation into one Plot Elements-managed auto text element with shadowed text-box styling, stable ID tracking, and drag support in Plot Elements workflows.
- Added bottom subplot styling controls in `Plot Settings...` for `fig_cycle_timeline`:
  - bar color
  - bar alpha
  - bar-label font size
  - bar-label color
- Top subplot trace visual tuning remains in `Data Trace Settings...` for timeline traces.
- Timeline sync scope remains persistent edits only; transient toolbar pan/zoom viewport state does not propagate.

### v4.15.2 Release Note (Startup Error Fix + Startup/Rust Guard Regression Hardening)
- Fixed startup warmup-budget error handling in startup tab warmup resolution.
- Added targeted startup regressions for:
  - shadowed startup warmup-budget attribute handling,
  - splash clear behavior that must skip post-reveal tab warmup.
- Updated rust capability readiness-warning regression coverage to keep backend readiness while surfacing toolchain warnings.
- Scientific/model output contracts remain unchanged; scope is startup reliability hardening.

### v4.15.1 Release Note (Advanced Plotting Wizard + Interactive HTML Final Report Refactors)
- Refactored Advanced Plotting Wizard helpers and rendering pathways, including:
  - metric-id derivation and metric-part extraction helpers,
  - deterministic layer payload normalization for mixed-layer rendering.
- Added targeted Advanced Plotting Wizard regressions for:
  - v1-to-v2 spec migration renderability,
  - mixed-layer validation/render smoke,
  - metric-catalog field coverage and deterministic layer-state ordering.
- Refactored interactive HTML Final Report dashboard output path and added targeted regressions for:
  - interactive dashboard contract coverage,
  - non-tight page-embedding render behavior.
- Scientific/model output contracts remain unchanged; scope is refactor reliability and rendering-contract hardening.

### v4.15.0 Release Note (Remaining Heavy Tabs + Startup Performance Hardening)
- Startup responsiveness hardening:
  - splash close now targets interactive tab readiness (Data/Columns/Plot path) instead of waiting on heavy tab warmup completion,
  - heavy warmup and Rust policy prewarm continue in bounded post-reveal background stages.
- Startup polling/perf controls:
  - readiness checks now use short-lived memoization and heavy-check throttling to reduce repeated expensive probes,
  - low-priority queue backpressure controls reduce callback starvation during non-critical warmup/prefetch workloads.
- Advanced Speciation runtime-path optimization:
  - analysis runtime payload and timeline normalization now reuse bounded caches keyed by workflow/profile/data signatures,
  - explicit invalidation hooks clear these caches on workspace reset/clear paths.
- Final Report / Compare / Ledger optimization:
  - Final Report reuses page-build intermediates keyed by report-state hashes to avoid full rebuilds on navigation-only changes,
  - Compare reuses prepared render contexts in async refresh paths,
  - Ledger reuses sort/filter indices and performs chunked table repaints for improved responsiveness on large row sets.
- Rust integration policy:
  - startup/background prewarm now probes kernels using bounded synthetic/capped-sample payloads,
  - strict parity checks remain enforced with immediate Python fallback on unhealthy/mismatch outcomes.
- Added repeatable profiling harness assets:
  - `scripts/perf/run_startup_import_profile.py`
  - `scripts/perf/run_hotspot_bench.py`
  - `scripts/perf/generate_flamegraph.py`
  - `docs/perf/README.md` and latest generated artifacts.
- Scientific/model output contracts remain unchanged; optimization scope is startup scheduling, memory-aware caching, and UI/worker orchestration.

### v4.14.4 Release Note (Round 1 Performance Optimization + Profile-Scoped Analysis Restore)
- Implemented round-one low-risk performance optimization for:
  - **Data**
  - **Columns**
  - **Plot Settings**
  - **Cycle Analysis**
- Data-tab performance updates:
  - workbook sheet-name cache keyed by workbook identity (`absolute path + file stat signature`),
  - reduced redundant multi-sheet listbox rebuild churn when source and selection state are unchanged.
- Columns-tab performance updates:
  - multi-sheet apply now reuses per-sheet/per-column numeric conversions,
  - missing-sheet fallback reads occur at most once per sheet per apply operation.
- Plot Settings Auto Title updates:
  - trace-driven preview recomputation now debounced for keystroke/event bursts,
  - full-dataset datetime bounds are cached and invalidated on data/column changes.
- Cycle Analysis developer-control update:
  - canonical key `dev_enable_parallel_compute` is now used consistently in recompute paths,
  - legacy `dev_parallel_compute` is still read only as compatibility fallback.
- Analysis persistence restore fix:
  - restore matching now respects profile-load target identity during profile load lifecycle,
  - persisted Analysis payloads from another profile no longer hydrate when loading a different profile.
- Existing chemistry/model behavior remains unchanged aside from corrected profile-scoped restore behavior.

### v4.14.2 Release Note (Advanced Speciation Analysis UX Reliability + Dense Analytics)
- Added drop-time collision resolution to shared output workspace panel editing:
  - freeform drag remains unconstrained during movement,
  - overlaps are resolved on release with snap-grid and min-size/bounds normalization.
- Preserved drag reliability safeguards:
  - active-panel raise on interaction start,
  - drag-state refresh guard,
  - debounced workspace reflow using working layout.
- Expanded workspace panels with dense analytics:
  - **KPI Status Strip**
  - **Residual And Quality Analytics**
  - **Distribution Diagnostics**
- Added persisted dense analytics visibility scope (`analysis_only` vs `all_workflows`) in workspace settings.
- Improved Analysis table usability:
  - horizontal scrollbar support for cycle comparison and cycle timeline tables,
  - **Fit All Visible** actions,
  - separator double-click autofit,
  - persisted column widths by active workflow/profile context.
- Kept solver/speciation chemistry behavior unchanged.

### v4.14.0 Release Note (Analysis Input Redesign + Shared Freeform Output Workspace)
- Reworked Analysis inputs into one focused cluster covering imported basis, chemistry targets, measured-pH anchors, and target-pH controls.
- Added sticky top **Analysis Workflow Actions** controls:
  - **Import from Cycle Analysis**
  - **Run Analysis**
  - option toggles for refresh, anchor relearning, compatible learned history, and ML pH
  - shared `Cycle timeline plot title`
- Replaced fixed lower output stacking with a shared freeform output workspace used across Planning/Analysis/Reprocessing.
- Added panel-level drag + resize interaction with snap-grid behavior and minimum-size/bounds clamping.
- Added persisted layout layers with precedence:
  - `default -> global -> profile override`
- Added layout editor actions:
  - **Save as Global Default**
  - **Save as Profile Override**
  - **Revert to Global**
  - **Reset Current Layout Layer**
- Profile-override save behavior is disabled when no active profile exists, with explicit status messaging.
- Preserved existing solver/speciation behavior and dashboard tile customization semantics (`analysis_dashboard_state` unchanged).
- Added targeted regressions for sticky action bar wiring, workspace panel registry, snap/min-size/bounds behavior, layout precedence, profile-action enablement, wheel handoff, and cross-workflow workspace availability.

### v4.13.6 Release Note (Calculation Transparency Upgrade)
- Added a top-level **Calculation Overview** section with raw LaTeX equations for pH, speciation, activity correction, requirement precedence, completion metrics, target gap, and forecast.
- Added model-by-model derivation documentation for:
  - Debye-Huckel Full
  - Debye-Huckel Capped
  - Davies Limited
  - Pitzer Lite
  - Aqion Closed
  - NaOH-CO2 Pitzer HMW (deepest detail)
- Expanded Advanced Speciation Math Viewer sections to include symbolic equations, substitutions, evaluated results, units, and explanatory notes for:
  - inputs/constants/basis conversions,
  - active-model pH/speciation pathway,
  - CO2 requirement/completion/forecast derivations,
  - cycle-level derivations.
- Added Math Viewer cycle scope selector (default `Latest`) for cycle-specific derivation filtering while retaining global sections.
- Added dedicated NaOH Pitzer traceability entries for context normalization, Rust/Python health-gated path routing, and downstream species terms that feed dashboard metrics.
- Added targeted regressions covering cycle selector behavior, section/LaTeX payload completeness, requirement-source precedence, and NaOH Pitzer detail-section emission.

### v4.13.5 Release Note (Analysis CO2 Parity + pH Alignment + Hybrid ML Correction)
- Analysis runtime now prefers cycle-derived reference traces as the primary source and uses planning reference only as fallback:
  - `analysis_reference_trace_source = analysis_cycle` when cycle-derived trace is available.
  - `analysis_reference_trace_source = planning_fallback` only when cycle-derived trace is unavailable.
- Added Analysis action/runtime metadata for deterministic traceability:
  - `analysis_reference_trace_source`
  - `analysis_last_action`
  - `ml_correction_applied`
  - `ml_training_sample_count`
  - `ml_fit_error`
- Added a shared selected-cycle resolver so `Current Cycle`, `Simulation Compare`, `Speciation Snapshot`, and mapped pH text all read from aligned selected-cycle rows.
- Updated Speciation Snapshot pH source policy:
  - canonical user-facing pH lines are selected-cycle aligned,
  - solver-context thermo pH line removed from this tile and moved to Runtime diagnostics text.
- Added hybrid Analysis pH correction pipeline:
  - baseline measured-anchor calibration,
  - residual ML ridge correction over chemistry + cycle features,
  - non-increasing corrected-pH enforcement for cumulative CO2 dosing,
  - equilibrium-consistent carbonate fraction recomputation from corrected pH.
- Added global incremental ML stores/settings (chemistry-gated compatibility):
  - `analysis_ml_training_store`
  - `analysis_ml_model_state`
  - `analysis_apply_ml_correction_default`
  - `analysis_ml_model_version`
- Added per-cycle additive timeline fields:
  - `ml_corrected_ph`
  - `ml_corrected_fractions`
- Added Analysis input toggle:
  - **Use ML-corrected pH in this run** (default ON).
- Current deterministic action semantics are controlled by the **Run Analysis** option toggles:
  - refresh imported cycle payload before solving,
  - relearn calibration from current measured pH anchors,
  - include compatible learned anchors/history,
  - apply guarded ML-corrected pH when available.

### v4.13.4 Release Note (Tab-Aware Data Trace + Deterministic Timeline Export Anchor)
- Data Trace Settings now resolves trace rows by active plot tab context:
  - cycle timeline tab opens timeline trace keys,
  - combined/core tabs keep their existing trace-key sets.
- Timeline trace settings persist under `cycle_plot_prefs.trace_series` while combined/core trace settings remain in `scatter_series`.
- Timeline Data Trace controls now support and apply:
  - `enabled`, `color`, `marker`, `size`, `linestyle`, `linewidth`, `zorder`, `start_x`.
- Timeline trace enable/disable and advanced overrides are applied in both display and export figure builds.
- Timeline export legend clearance now uses a deterministic export-prepare path with bottom-wide safe anchor + bottom margin floor before final export draw.
- Export-mode overlap retry/guard loops were simplified to avoid redundant multi-pass behavior; overlap diagnostics remain available for troubleshooting.

### v4.13.3 Release Note (Cycle Timeline New Tab + Generated-Tab Pipeline Reuse)
- Added **Open Plot in New Tab** beside **Plot Preview** in Advanced Speciation timeline actions.
- Cycle timeline now supports profile-backed generated notebook rendering (`fig_cycle_timeline_tab`) mapped to shared plot ID `fig_cycle_timeline`.
- New timeline notebook tab uses combined-style generated-tab controls and lifecycle routing (open/refresh/save/export/close) without duplicating render pipeline logic.
- Re-open behavior reuses one timeline notebook tab instance; users manually refresh after workflow reruns.
- Split **Selected-Cycle Notes And Export** controls into two rows (interactive row + export/navigation row) for clearer workflow grouping.

### v4.13.2 Release Note (Timeline Export Legend Parity + Analysis Restart Rehydrate)
- Cycle timeline plot export now captures current display legend overrides immediately before export build so exported main-legend placement matches live/preview placement.
- Timeline export save-path parity remains unchanged (no `bbox_inches="tight"` crop path reintroduced).
- Startup Advanced Speciation refresh now routes restored workflow payloads through the shared widget rehydrate path so Analysis timeline/dashboard surfaces repopulate consistently after restart when context/signatures match.
- Added regression coverage for startup widget-path Analysis restore behavior.

### v4.13.0 Release Note (Analysis UX Consolidation + Unified Scrolling)
- Analysis dashboard now uses a core-first six-tile hierarchy:
  - **Analysis Overview / Mode Context**
  - **Key Results Summary**
  - **Target Gap & Forecast**
  - **Speciation / Equilibrium Breakdown**
  - **Inputs / Assumptions / Context**
  - **Warnings / Diagnostics**
- Lower-priority Analysis detail tiles remain configurable/accessible, but are hidden by default to reduce vertical sprawl.
- Analysis actions were relocated into one colocated **Input & Controls** card in Analysis workflow inputs:
  - **Import from Cycle Analysis**
  - **Run Analysis**
  - run option toggles
  - shared `Cycle timeline plot title`
- Analysis tab wheel routing now uses unified outer scrolling with local-widget edge handoff:
  - Text/Listbox/Treeview widgets consume wheel input while they can scroll.
  - At top/bottom boundaries, wheel input is handed off to the outer Analysis scroll region.
  - Analysis-specific local text wheel-capture bindings were removed to prevent dead-end scroll traps.
- No chemistry/speciation/equilibrium solver logic was changed by this UX refactor.

### v4.12.3 Release Note (Equilibrium-Primary pH Presentation Contract)
- Advanced Speciation workflows now present one authoritative pH method to users: guidance/equilibrium target-state estimate.
- Planning, Analysis, and Reprocessing timeline tables/plots/callouts now label primary pH as **Equilibrium pH (Guidance)**.
- Timeline/export/report payloads now treat `equilibrium_ph` as canonical.
- `final_ph` and `final_pH` are retained as backward-compatible aliases to the same equilibrium value.
- Fixed-`pCO2` trajectory endpoint pH is no longer presented as a competing final displayed method.

### v4.12.0 Release Note (Global Measured-pH Learning + Developer Tools Runtime Manager)
- Added global measured-pH anchor learning stores (`analysis_global_measured_ph_anchor_library`, `analysis_anchor_learning_history`) so anchor knowledge is not profile-scoped.
- Added startup migration from legacy per-profile calibration cache (`analysis_uptake_calibration_profiles`) into the global anchor/history stores.
- Updated Analysis anchor and prior resolution to reuse compatible global rows with gates:
  - model key exact match,
  - NaOH concentration relative delta `<= 25%`,
  - temperature delta `<= 8.0 C`.
- Added Developer Tools Runtime action **Manage Global Measured pH Anchors...** with shared-library CRUD and history reset controls.
- Updated Developer Tools window behavior:
  - tab content is now scrollable,
  - default/minimum window size increased for full control visibility,
  - Regression Checks now uses a draggable split with persisted ratio.
- Added Analysis-tab **Target pH Controls** directly under **Measured pH Anchors** while preserving synchronized slider state across workflows.
- Extended cycle timeline preview legend/layout parity by forcing timeline layout-manager verification before final preview draw.
- Added scaffold-only future extensibility for simulation exports and calculated traces:
  - normalized simulation export dataframe contract builder,
  - workbook column mapping settings scaffold (`simulation_export_workbook_column_mapping`),
  - combined calculated-trace extension hook (disabled by default in `v4.12.0`).

### v4.11.1 Release Note (Cycle Timeline Legend Sync + Export Render Parity)
- Fixed Cycle Timeline preview legend drag sync so top/bottom legend drag positions persist to display on preview close.
- Added timeline preview drag-release legend tracking callbacks so role-specific (`top`/`bottom`) legend overrides are captured immediately after drag completion.
- Fixed timeline legend location normalization to preserve valid out-of-range draggable tuple positions instead of dropping them.
- Added close-time timeline layout verification after preview legend sync to minimize bottom legend overlap with x-label and x-tick labels.
- Aligned timeline plot export save behavior with combined export path by removing timeline `bbox_inches="tight"` cropping.
- Added regressions for out-of-range tuple capture, preview drag-release override capture, and timeline export save-kwargs parity.

### v4.11.0 Release Note (Cycle Timeline Layout Manager + Splash-Gated Verification)
- Added a dedicated **Layout Manager...** button beside **Plot Preview** in the Cycle Speciation Timeline actions row.
- Added a timeline-specific layout-manager dialog with controls for:
  - enable/disable,
  - strict mode,
  - max solve passes,
  - legend/xlabel conflict checks,
  - right-axis label/tick conflict checks,
  - min/max legend-to-xlabel gap,
  - minimum axis-label-to-tick-label gap.
- Timeline layout verification now runs behind splash/loading overlays when layout-driving signatures change.
- Added signature-based verification triggers so display/preview solves react to timeline layout-manager settings, axis spacing settings, legend mode, and figure geometry changes.
- Fixed Cycle CO2 axis label padding behavior so `pco2_axis_labelpad` now changes final attached right-label spacing.
- Added targeted regressions for layout-manager conflict auto-fix paths, splash gating behavior, preview rebuild-on-apply behavior, and preference normalization round-trip.

### v4.10.0 Release Note (Anchor Learning + Warning Context Alignment)
- Added Analysis anchor-learning controls in Developer Tools Runtime diagnostics:
  - learning enabled toggle,
  - terminal pH low/high range,
  - terminal objective weight,
  - reset learned anchor history for active profile,
  - dump anchor-learning diagnostics snapshot.
- Extended measured-pH calibration payloads (Rust and Python) with anchor usage diagnostics, prior-learning usage diagnostics, terminal-objective metadata, objective component breakdown, and endpoint diagnostics.
- Added context-separated warning assembly/rendering so forced pH warnings are shown in a dedicated **Forced Scenario Context** section and no longer conflict with primary snapshot ionic strength/charge residual values.
- Added Analysis alignment-audit pass that reconciles timeline tail vs dashboard summary mismatches and surfaces audit status/mismatch diagnostics.
- Speciation Snapshot dashboard tile now reports anchor usage counts/source breakdown and terminal-objective diagnostics.

### v4.9.2 Release Note (Cycle Timeline Layout + Advanced Speciation Tile Stacking)
- Fixed Advanced Speciation workflow tile host ordering so **Detailed Math Preview** remains below **Cycle Speciation Timeline Explorer**.
- Updated cycle timeline layout solving to include bottom legend spacing relative to the shared x-label band.
- Kept the cycle CO2 uptake axis attached while applying `pco2_axis_spine_offset` to shift the right-side y-label outside the tick-label column.
- Added regressions for timeline bottom-legend/xlabel overlap prevention, attached-axis label offset application, and timeline/math tile row ordering.

### v4.9.1 Release Note (Rust Import Hardening + Analysis Persistence/Layout Updates)
- Rust setup now runs interpreter-pinned subprocess verification of extension import path, interface id/version, and required kernels.
- Added startup/runtime `restart_required` state when subprocess verification passes but in-process module reload remains stale/deprecated.
- Startup preflight, workflow setup, and Developer Tools validation now report restart-required cleanly and avoid repeated misleading install loops.
- Analysis measured-pH anchor row editor now persists globally in `settings["solubility_inputs"]` and restores deterministically on tab build.
- **Analysis Actions** moved out of dashboard tiles to a dedicated panel directly below **Guided Steps**.
- Legacy dashboard settings containing `analysis_actions` are auto-normalized to current tile schema.
- Target pH slider synchronization is re-applied after control wiring, on workflow tab changes, and on initial tab render.

### v4.8.6 Release Note (Analysis Dashboard Consolidation + Forecasting)
- Analysis workflow input mode was consolidated into Analysis dashboard tiles for controls, KPIs, visuals, and warnings/math context.
- Added `Target Gap & CO2 Needed` tile to emphasize corrected cumulative uptake, required total uptake to target pH, and additional CO2 demand.
- Added `Forecast to Target` tile with slowdown-aware forecasting (knee detection, pre/post trend rates, projected remaining cycles/time, confidence).
- Analysis slider target pH now synchronizes and persists with forced-target mirror values so warnings and math context use the active slider value.
- `Key Metrics` panel was removed from Analysis workflow input mode because equivalent coverage is provided by Speciation Snapshot/dashboard summaries.
- Timeline bottom-legend drag sync now captures bbox placement semantics and keeps wide-under-x-axis legends visible by reserving extra bottom subplot margin.
- Analysis run/recompute result restore now requires matching workspace, analysis-input, and cycle signatures before auto-restore.

### v4.8.5 Release Note (Timeline Title Commit + Job Information Default)
- Cycle Speciation Timeline title edits now commit on explicit input actions (`Enter` and `FocusOut`) instead of per-keystroke persistence.
- Timeline title commit now applies through a lightweight title redraw path, avoiding full timeline refresh loops during title typing.
- Default timeline title now derives from `Suptitle (Job Information)` with canonical format `<Job Information> Reaction Simulation`.

### v4.8.4 Release Note (Timeline Preview Legend Sync)
- Cycle Timeline Plot Preview now enables draggable main-legend editing parity with combined preview behavior.
- Closing Timeline Plot Preview now applies the dragged preview legend position to the displayed timeline legend.
- Timeline plot exports now honor the current in-session timeline legend location captured from preview drag actions.

### Common errors and recovery
- Error: solver/model unavailable.
  - Recovery: verify optional dependencies and fallback behavior; re-run in supported mode.
- Error: timeline export unavailable.
  - Recovery: ensure timeline rows are populated and required optional table dependency is installed.
- Error: Analysis timeline main legend missing or off-canvas in preview/export.
  - Recovery: update to `v4.8.1+`; timeline legend refresh now preserves valid user placement and auto-recovers to an on-canvas anchor when stale/off-canvas state is detected.
- Error: timeline legend position snaps back after dragging it in Timeline Plot Preview.
  - Recovery: update to `v4.11.1+`; preview drag-release and close-time sync now persist role-specific timeline legend positions to display/export state.
- Error: exported timeline main legend does not match the current live/preview legend placement.
  - Recovery: update to `v4.13.2+`; export now captures display legend overrides immediately before export build.
- Error: bottom timeline legend still overlaps x-label/x-tick labels in Plot Preview.
  - Recovery: update to `v4.12.0+`; preview build now reruns role-aware legend registration and timeline layout-manager verification before final preview draw.
- Error: measured pH anchors entered in one profile are not influencing another profile’s Analysis predictions.
  - Recovery: update to `v4.12.0+`; anchor learning is now global with chemistry-compatibility gating, and shared data can be managed from Developer Tools -> Runtime -> Manage Global Measured pH Anchors.
- Error: timeline title input appears to trigger repeated refresh/select loops while typing.
  - Recovery: update to `v4.8.5+`; title edits now commit on `Enter`/`FocusOut`, and typing alone no longer runs full timeline refresh.
- Error: cycle CO2 uptake y-label overlaps the lower-panel right-axis tick labels.
  - Recovery: update to `v4.9.2+`; timeline layout now applies right-label offset placement while keeping the axis attached.
- Error: changing Cycle CO2 axis label padding does not change timeline right-label spacing.
  - Recovery: update to `v4.11.0+`; attached right-label x solving now includes `pco2_axis_labelpad`, and layout verification reruns when timeline layout settings change.
- Error: selected cycle mismatch.
  - Recovery: re-sync cycle selection and refresh dashboard/timeline views.
- Error: measured pH anchor not applied.
  - Recovery: confirm Analysis workflow is active, the anchor cycle is within detected cycle count, pH is in `[0, 14]`, and **Relearn anchors** is checked before clicking **Run Analysis**.
- Error: Warnings / Narrative / Math Context says "No measured pH provided" even after anchor recompute.
  - Recovery: update to `v4.8.3+`; Analysis guidance now consumes `Measured pH anchor` when final/slurry pH fields are empty and anchor cycle is valid.
- Error: Analysis progress requests Planning-only delta-P/manual CO2-per-cycle inputs.
  - Recovery: update to `v4.8.2+`; Analysis mode now builds fallback reference traces from cycle uptake + Analysis chemistry inputs and no longer requires Planning-only controls for progress text.
- Error: Analysis warnings still display a stale forced target pH value after moving the slider.
  - Recovery: update to `v4.9.1+`; Analysis slider sync now re-applies on workflow changes and initial tab load in addition to direct slider movement.
- Error: latest Analysis run is missing after restart even though dataset/profile context did not change.
  - Recovery: update to `v4.13.2+`; startup refresh now rehydrates Analysis timeline/dashboard widgets from persisted matching-context results.
- Error: Forced warning text appears to conflict with Speciation Snapshot ionic strength or charge residual.
  - Recovery: update to `v4.10.0+`; warnings are now context-separated and forced-scenario diagnostics are rendered under explicit forced context headers with their own metrics.
- Error: Rust backend install/build reports failure even though build succeeded and interface appears current.
  - Recovery: update to `v4.9.1+`; runtime now reports `restart_required` when the current process holds a stale extension image and restart the app to activate Rust acceleration.
- Error: dragged bottom legend in Cycle Timeline preview is clipped or does not sync on close.
  - Recovery: update to `v4.11.1+`; timeline preview now captures role-specific drag state reliably and reruns bounded layout verification after close-time legend apply.

### Related exports/artifacts
- Solubility summary PNG
- Solubility CSV/JSON
- Timeline CSV/plot/table exports

![Advanced speciation and equilibrium workflow](assets/screenshots/08-advanced-speciation-equilibrium.png)
*Figure 8. Advanced Solubility workflow with cycle timeline, exports, and ledger handoff.*

---

<a id="calculation-overview"></a>
## Calculation Overview

### Purpose and scope
This section is the calculation traceability contract for `v4.13.6`. It explains how displayed values are computed in Advanced Speciation and Analysis dashboards.

- Math Viewer is **active-model only** per run.
- Math Viewer includes a **cycle selector** and defaults to **Latest** cycle.
- Equations below are raw LaTeX blocks (no external MathJax dependency).
- Solver chemistry behavior is unchanged in this release; transparency and traceability were expanded.

### Symbols, units, and constants

```latex
\begin{aligned}
&m_{\mathrm{CO_2}} &&\text{CO}_2\text{ mass (g)} \\
&n_{\mathrm{CO_2}} &&\text{CO}_2\text{ moles (mol)} \\
&MW_{\mathrm{CO_2}} &&\text{molar mass of CO}_2\ (\mathrm{g/mol}) \\
&m_{\mathrm{NaOH}} &&\text{NaOH mass (g)} \\
&MW_{\mathrm{NaOH}} &&\text{molar mass of NaOH}\ (\mathrm{g/mol}) \\
&V &&\text{solution volume (L)} \\
&I &&\text{ionic strength (mol/L)} \\
&C_T &&\text{total inorganic carbon concentration} \\
&K_{a1},K_{a2},K_w &&\text{carbonate/water equilibrium constants} \\
&\alpha_0,\alpha_1,\alpha_2 &&\text{fractions of }H_2CO_3^\ast,\ HCO_3^-,\ CO_3^{2-} \\
&\mathrm{pH} &&-\log_{10}[H^+] \\
&m_{\mathrm{required}} &&\text{total CO}_2\text{ required to hit target pH (g)} \\
&m_{\mathrm{uptake}} &&\text{cumulative uptake used by completion/gap tiles (g)}
\end{aligned}
```

### Carbonate equilibria, pH, and temperature-adjusted constants

```latex
\begin{aligned}
K_{a1} &= 10^{-pK_{a1}}, \\
K_{a2} &= 10^{-pK_{a2}}, \\
K_w &= 10^{-pK_w}, \\
\mathrm{pH} &= -\log_{10}[H^+], \\
[OH^-] &= \frac{K_w}{[H^+]}.
\end{aligned}
```

When temperature-adjusted constants are enabled, the solver resolves \(K_{a1}, K_{a2}, K_w\) from the selected temperature, then propagates those values through speciation and residual equations.

### Speciation fractions and species concentrations

```latex
\begin{aligned}
D &= [H^+]^2 + K_{a1}[H^+] + K_{a1}K_{a2}, \\
\alpha_0 &= \frac{[H^+]^2}{D}, \\
\alpha_1 &= \frac{K_{a1}[H^+]}{D}, \\
\alpha_2 &= \frac{K_{a1}K_{a2}}{D}, \\
[H_2CO_3^\ast] &= \alpha_0 C_T,\quad
[HCO_3^-] = \alpha_1 C_T,\quad
[CO_3^{2-}] = \alpha_2 C_T.
\end{aligned}
```

### Ionic strength and activity-correction equations

```latex
I=\frac{1}{2}\sum_i c_i z_i^2
```

Debye-Huckel (full/capped):

```latex
\log_{10}\gamma_i=-\frac{A z_i^2\sqrt{I}}{1+B a_i\sqrt{I}}
```

Davies (limited):

```latex
\log_{10}\gamma_i=-A z_i^2\left(\frac{\sqrt{I}}{1+\sqrt{I}}-0.3I\right)
```

Pitzer-lite:

```latex
\ln\gamma_i=f(I)+\sum_j m_j(2B_{ij}+ZC_{ij})+\cdots
```

### Closed-system vs fixed-\(pCO_2\) residual equations and charge balance

Closed-system charge residual root:

```latex
f([H^+])=[H^+]+[Na^+]-[OH^-]-[HCO_3^-]-2[CO_3^{2-}]=0
```

Fixed-\(pCO_2\) boundary:

```latex
[H_2CO_3^\ast]=p_{\mathrm{CO_2}}K_H
```

General charge-balance expression used for diagnostics:

```latex
R_q=[\text{cations}]-[\text{anions}]
```

### CO2 dosing stoichiometry (NaOH / Na2CO3 / NaHCO3 transitions)

```latex
\begin{aligned}
\text{Stage 1: }&2\mathrm{NaOH}+\mathrm{CO_2}\rightarrow \mathrm{Na_2CO_3}+H_2O \\
\text{Stage 2: }&\mathrm{Na_2CO_3}+\mathrm{CO_2}+H_2O\rightarrow 2\mathrm{NaHCO_3}
\end{aligned}
```

Mass-mole conversions:

```latex
n_{\mathrm{CO_2}}=\frac{m_{\mathrm{CO_2}}}{MW_{\mathrm{CO_2}}},\quad
n_{\mathrm{NaOH}}=\frac{m_{\mathrm{NaOH}}}{MW_{\mathrm{NaOH}}}
```

### Required CO2 logic and precedence

Requirement source precedence is deterministic:

```latex
\text{guidance\_model} \;\rightarrow\; \text{measured\_ph\_calibration} \;\rightarrow\; \text{planning\_reference}
```

If guidance-model additional CO2 is available:

```latex
\begin{aligned}
m_{\mathrm{additional}} &= m_{\mathrm{guidance\ additional}}, \\
m_{\mathrm{required}} &= m_{\mathrm{uptake}} + m_{\mathrm{additional}}.
\end{aligned}
```

Else if calibration total requirement is available:

```latex
\begin{aligned}
m_{\mathrm{required}} &= m_{\mathrm{calibration\ total}}, \\
m_{\mathrm{additional}} &= \max\left(m_{\mathrm{required}}-m_{\mathrm{uptake}},0\right).
\end{aligned}
```

Else planning-reference fallback:

```latex
\begin{aligned}
m_{\mathrm{required}} &= m_{\mathrm{planning\ reference\ final}}, \\
m_{\mathrm{additional}} &= \max\left(m_{\mathrm{required}}-m_{\mathrm{uptake}},0\right).
\end{aligned}
```

And:

```latex
n_{\mathrm{required}}=\frac{m_{\mathrm{required}}}{MW_{\mathrm{CO_2}}}
```

### Completion metrics, target gap, and forecast

Raw planning completion:

```latex
C_{\mathrm{raw}}=\mathrm{clamp}\left(\frac{m_{\mathrm{raw\ uptake}}}{m_{\mathrm{planning\ reference}}},0,1\right)\times 100
```

Corrected planning completion:

```latex
C_{\mathrm{corr}}=\mathrm{clamp}\left(\frac{m_{\mathrm{corrected\ uptake}}}{m_{\mathrm{planning\ reference}}},0,1\right)\times 100
```

Equivalence completion:

```latex
C_{\mathrm{eq}}=\mathrm{clamp}\left(\frac{m_{\mathrm{uptake}}}{m_{\mathrm{equivalence}}},0,1\right)\times 100
```

Requirement-relative completion (guidance-gap progress bar interpretation):

```latex
C_{\mathrm{required}}=\mathrm{clamp}\left(\frac{m_{\mathrm{uptake}}}{m_{\mathrm{required}}},0,1\right)\times 100
```

Target gap:

```latex
\Delta m_{\mathrm{target}}=\max\left(m_{\mathrm{required}}-m_{\mathrm{uptake}},0\right)
```

Forecast:

```latex
\begin{aligned}
N_{\mathrm{remaining}}&=\frac{\Delta m_{\mathrm{target}}}{r_{\mathrm{tail}}}, \\
T_{\mathrm{remaining}}&=N_{\mathrm{remaining}}\cdot \bar{t}_{\mathrm{cycle}}
\end{aligned}
```

### Model-by-model pathway details

#### Debye-Huckel Full
- Uses full ionic-strength-dependent Debye-Huckel activity correction.
- Predicted pH comes from equilibrium solve with activity-adjusted terms.
- Speciation uses \(\alpha_0,\alpha_1,\alpha_2\) with solved \(H^+\).
- Required CO2 is still dashboard precedence-driven (guidance -> calibration -> planning), not a separate model-only requirement channel.

#### Debye-Huckel Capped
- Same equation family as Debye-Huckel Full.
- Applies ionic-strength capping safeguards for stability/validity bounds.
- Downstream pH/speciation and requirement tiles follow the same mapping contract.

#### Davies Limited
- Uses Davies activity equation in limited ionic-strength regime.
- pH/speciation derive from charge/equilibrium solve under Davies \(\gamma_i\) corrections.
- Requirement/completion/forecast metrics are computed by shared summary logic after solve outputs are available.

#### Pitzer Lite
- Uses reduced Pitzer interaction terms (\(B_{ij}, C_{ij}\)-style virial interactions).
- pH/speciation are produced with interaction-adjusted activities.
- Requirement/forecast use the same precedence and tile equations as other models.

#### Aqion Closed
- Uses closed-system charge-balance root form as primary boundary behavior.
- pH/speciation are computed from closed-system residual and carbonate fractions.
- Requirement metrics stay in shared dashboard summary path.

#### NaOH-CO2 Pitzer HMW (deepest detail)
This is the deepest and most traceable model path in the viewer/manual.

Context normalization:

```latex
\begin{aligned}
kg_{\mathrm{water}} &= \frac{m_{\mathrm{water}}}{1000}, \\
m_{\mathrm{NaT}} &= \frac{m_{\mathrm{NaOH}}/MW_{\mathrm{NaOH}}}{kg_{\mathrm{water}}}, \\
m_{CT} &= \frac{m_{\mathrm{CO_2}}/MW_{\mathrm{CO_2}}}{kg_{\mathrm{water}}}
\end{aligned}
```

Core solve outputs surfaced:

```latex
C_T=[H_2CO_3]+[HCO_3^-]+[CO_3^{2-}]
```

Runtime path gating:
- Rust path is used only when backend health/payload/parity guards pass.
- Python fallback is fail-closed and remains authoritative when Rust is unavailable/incompatible/unhealthy.
- The resulting pH/speciation feed requirement/completion/forecast equations exactly through the same shared summary contract.

### Math Viewer stepwise contract
Each key entry in the expanded Math Viewer uses:

1. symbolic equation,
2. substituted numeric form,
3. evaluated result,
4. units,
5. optional explanatory detail.

Sections emitted:
- `Inputs / Constants / Basis Conversions`
- `Active-Model pH / Speciation Pathway`
- `CO2 Requirement / Completion / Forecast`
- `Cycle-Level Derivations`
- `NaOH Pitzer HMW Detail` (active model = NaOH Pitzer)

Cycle selector behavior:
- `Latest` is default.
- Cycle-specific entries filter to selected cycle.
- Non-cycle global entries remain visible.

### Equation-to-UI mapping table

| Equation / block | UI field(s) | Runtime key(s) / source |
| --- | --- | --- |
| \( \mathrm{pH}=-\log_{10}[H^+] \) and model solve | `Equilibrium pH (Guidance)`, Speciation Snapshot pH lines | `equilibrium_ph`, `latest_*_ph` channels |
| \( \alpha_i \) fraction equations | Speciation Snapshot fractions, cycle-table fraction columns | `fractions`, `latest_corrected_fractions` |
| \( C_T=[H_2CO_3]+[HCO_3^-]+[CO_3^{2-}] \) | NaOH Pitzer detail, speciation diagnostics | model concentrations payload |
| Requirement precedence + \(m_{\mathrm{required}}\) | Target Gap & CO2 Needed tile, Forecast tile, summary text | `co2_requirement_source`, `co2_required_for_target_ph_g` |
| \( \Delta m_{\mathrm{target}}=\max(m_{\mathrm{required}}-m_{\mathrm{uptake}},0) \) | `CO2 left to target` / gap bars | `additional_co2_required_g` |
| \( C_{\mathrm{raw}}, C_{\mathrm{corr}} \) | Completion gauges and reaction-progress text | `planning_completion_pct`, `corrected_planning_completion_pct` |
| \( C_{\mathrm{eq}} \) | Equivalence progress metrics | `equivalence_completion_pct`, `corrected_equivalence_completion_pct` |
| \(N_{\mathrm{remaining}}, T_{\mathrm{remaining}}\) | Forecast to Target tile | `forecast_remaining_cycles`, `forecast_remaining_time_x`, `forecast_tail_rate_g_per_cycle` |
| Cycle dose conversion \( \Delta m = \Delta n \cdot MW \) | Cycle-Level Derivations entries | per-cycle `co2_moles`, `co2_g`, `co2_total_moles` |

---

<a id="compare-profiles-workflow"></a>
## Compare Profiles Workflow

### Purpose
Compare two profile runs side-by-side and quantify differential cycle/yield behavior.

### Preconditions
- Two valid profiles exist with usable cycle/analysis context.

### Inputs
- Compare tab profile selection controls.
- Side-specific plot settings and optional plot elements.
- Compare cycle table export controls.
- `Open In Cycle Analysis` action for side-specific marker review.

### Step-by-step actions
1. Open **Compare** tab.
2. Assign profile A and profile B.
3. Load each profile and validate status chips/diagnostics.
4. Configure side-specific titles and rendering overrides if needed.
5. Render both sides and inspect cycle/yield deltas.
6. Use `Open In Cycle Analysis` to inspect side marker fidelity.
7. Export compare cycle table CSV when needed.
8. Optionally export compare interactive HTML if used in your reporting flow.

### Expected outputs
- Side-by-side visual and table-based comparison evidence.

### Common errors and recovery
- Error: one side blank or stale.
  - Recovery: re-load profile bundle and re-render selected side.
- Error: mismatched axis ranges reduce comparability.
  - Recovery: enable/refresh locked x-axis behavior and verify common range policy.
- Error: compare table empty.
  - Recovery: ensure both profiles contain cycle outputs and cycle analysis completed.

### Related exports/artifacts
- Compare cycle table CSV
- Compare interactive HTML/report artifacts (if enabled in workflow)

![Compare profiles workflow](assets/screenshots/09-compare-profiles-workflow.png)
*Figure 9. Compare tab profile assignment, render, and export workflow.*

---

<a id="ledger-workflow"></a>
## Ledger Workflow

### Purpose
Capture cross-run metrics, support manual and prefilled entries, and export consolidated records.

### Preconditions
- Optional profile/speciation outputs ready for prefill.

### Inputs
- Ledger tab controls:
  - add/edit/remove rows
  - profile prefill actions
  - sort/filter options
  - custom columns/formula fields
  - CSV export

### Step-by-step actions
1. Open **Ledger** tab.
2. Add a new line manually or use profile/speciation prefill flow.
3. Confirm identifiers (`Project #`, `Batch #`, `Item #`) where required.
4. Review cycles, uptake, yield fields, and notes.
5. Apply sorting/filtering to focus the current review set.
6. Validate formula/custom-column outputs if configured.
7. Export visible ledger rows to CSV.

### Expected outputs
- Auditable run-level ledger entries suitable for operational tracking.

### Common errors and recovery
- Error: prefill values missing.
  - Recovery: ensure source profile contains cycle/speciation payloads and rerun prefill.
- Error: formula value invalid.
  - Recovery: correct formula expression and permitted field references.
- Error: export file empty.
  - Recovery: clear filters or ensure rows are visible before export.

### Related exports/artifacts
- Ledger CSV export
- Profile metadata + cycle/speciation metrics snapshots

![Ledger workflow](assets/screenshots/10-ledger-workflow.png)
*Figure 10. Ledger entry management, sorting/filtering, and CSV export.*

---

<a id="final-report-workflow"></a>
## Final Report Workflow

### Purpose
Assemble and export final, shareable reporting packages using selected sections and layout rules.

### Preconditions
- Required columns applied.
- Plot/cycle/speciation inputs available for selected report sections.

### Inputs
- Final Report tab controls:
  - title and narrative fields
  - section selection and ordering
  - orientation/layout mode
  - section captions/headers
  - template save/load actions
  - generation actions (`PDF`, `PNG`, `HTML`, combined)

### Step-by-step actions
1. Open **Final Report** tab.
2. Enter report title and required narrative metadata.
3. Select report sections and arrange section order.
4. Configure orientation and fit/layout mode.
5. Enable/disable section headers/captions and preview page layout.
6. Save or load report templates as needed.
7. Click **Generate Final Report...** and choose output type:
   - PDF
   - PNG summary
   - Interactive HTML
   - combined multi-format generation
8. Verify generated outputs and pagination/caption correctness.

### Expected outputs
- Report artifacts matching configured structure and styling.

### Common errors and recovery
- Error: report generation blocked by stale columns.
  - Recovery: run **Apply Column Selection** again and retry.
- Error: combined plot unavailable for report.
  - Recovery: regenerate combined plot and ensure required source traces exist.
- Error: HTML preview opens but missing pages.
  - Recovery: ensure selected sections produce renderable figures/tables.

### Related exports/artifacts
- Final report PDF pages
- Final report PNG summary
- Final report interactive HTML

![Final report workflow](assets/screenshots/11-final-report-generation.png)
*Figure 11. Final Report tab configuration and multi-format generation workflow.*

---

<a id="profiles-and-settings-persistence"></a>
## Profiles and Settings Persistence

### Purpose
Store and restore repeatable analysis state across sessions and datasets.

### Preconditions
- A valid configuration has been created in one session.

### Inputs
- Profiles menu actions.
- Settings persistence behavior (`settings.json` and `profiles/` payloads).

### Step-by-step actions
1. Configure tabs and workflows for the current run.
2. Save profile from Profiles menu.
3. Load profile in a future session and verify expected state restoration.
4. Confirm restored state across:
   - selected traces
   - plot settings
   - cycle markers (if captured)
   - compare and final report preferences
5. Export selected profile when needed for transfer/sharing.

### Expected outputs
- Consistent reproducibility for recurring workflows.

### Common errors and recovery
- Error: profile restore incomplete.
  - Recovery: confirm profile schema fields and re-save from current app version.
- Error: settings corruption symptoms.
  - Recovery: inspect/reset `settings.json`, then reload known-good profile.

### Related exports/artifacts
- `profiles/*.json`
- `settings.json`

---

<a id="troubleshooting-and-recovery-matrix"></a>
## Troubleshooting and Recovery Matrix

### Purpose
Provide actionable recovery paths for common user-impacting issues.

| Symptom | Likely cause | Recovery |
|---|---|---|
| Sheet selector empty | Workbook path invalid or locked file | Re-open workbook, verify path and file access |
| Apply Column Selection fails | Missing required mapping | Re-map required columns and apply again |
| Combined plot missing axis | Axis role not enabled/assigned | Enable right/third axis and confirm dataset assignment |
| Cycle count unrealistic | Detection tuning mismatch | Adjust smoothing/snap/refine thresholds and rerun |
| Speciation export unavailable | No valid analysis payload | Re-send cycle payload and rerun analysis |
| Compare rows empty | Missing cycle data in one profile | Recompute cycles and reload profile pair |
| Ledger prefill incomplete | Source profile missing metadata | Update source profile or fill fields manually |
| Final report blocked | Columns changed since last apply | Re-run Apply Column Selection, then regenerate |

### Related exports/artifacts
- Debug logs: `gl260_debug.log*`
- Validation helper: `scripts/validate_rust_backend.py`

---

<a id="advanced--power-user-appendix"></a>
## Advanced / Power User Appendix

### Purpose
Document optional runtime controls and diagnostics without interrupting core user flow.

### Included advanced topics
- Runtime/dependency diagnostics and capability checks.
- Developer Tools logging/performance controls.
- Optional Rust acceleration validation.
- Timeline table export validation utilities.
- Interpreter/environment consistency checks.

### Recommended advanced workflow
1. Use installer script for deterministic environment setup.
2. Validate runtime dependencies before benchmark-heavy operations.
3. Use diagnostics when output parity or performance behavior changes.
4. Keep fallback behavior available and verified.

![Advanced tools appendix](assets/screenshots/12-advanced-tools-appendix.png)
*Figure 12. Advanced tools and diagnostics appendix reference visual.*

---

<a id="screenshot-contract-and-asset-index"></a>
## Screenshot Contract and Asset Index

### Purpose
Define required structure and quality criteria for screenshot-driven documentation.

### Contract
- All manual images are stored in `docs/assets/screenshots/`.
- Filenames follow a numeric prefix for deterministic ordering.
- Every image reference includes descriptive alt text and a figure caption.
- UI-heavy sections should use numbered callouts in image content where practical.
- If UI changes invalidate screenshots, update both image and caption in same patch.

### Asset index

| Figure | File | Covered workflow |
|---|---|---|
| Figure 1 | `assets/screenshots/01-application-navigation-map.png` | Navigation map |
| Figure 2 | `assets/screenshots/02-data-import-sheet-selection.png` | Data import + sheet selection |
| Figure 3 | `assets/screenshots/03-column-mapping-apply.png` | Column mapping |
| Figure 4 | `assets/screenshots/04-plot-settings-overview.png` | Plot settings |
| Figure 5 | `assets/screenshots/05-combined-triple-axis-workflow.png` | Combined plot |
| Figure 6 | `assets/screenshots/06-plot-elements-editor.png` | Plot elements |
| Figure 7 | `assets/screenshots/07-cycle-analysis-auto-manual.png` | Cycle analysis |
| Figure 8 | `assets/screenshots/08-advanced-speciation-equilibrium.png` | Advanced speciation |
| Figure 9 | `assets/screenshots/09-compare-profiles-workflow.png` | Compare |
| Figure 10 | `assets/screenshots/10-ledger-workflow.png` | Ledger |
| Figure 11 | `assets/screenshots/11-final-report-generation.png` | Final report |
| Figure 12 | `assets/screenshots/12-advanced-tools-appendix.png` | Advanced appendix |

### Related maintenance rules
- Release updates must follow `RELEASE_CHECKLIST.md`.
- Do not merge user-facing workflow changes without manual updates.

---

## Versioning Note

This manual tracks application behavior for the currently active repository state and must be updated incrementally with each user-facing feature change.

## Reaction Dashboard endpoint calibration and sodium carbonate

Changing the reaction definition invalidates its previous endpoint calibration.
Running the dashboard with calibrated uptake rechecks the current charge, reaction
steps, pressure/temperature trace and endpoint settings. Completion accounts for
stoichiometric coefficients: the 2 NaOH : 1 Na2CO3 reaction reaches 100% theoretical
conversion at its defined product capacity, rather than displaying 50%.

For sodium carbonate, select the NaOH/CO2/Na2CO3 definition and enter the actual
starting-material charge, carbonate liquid volume, independent gas headspace and
gas temperature. The carbonate specification fields default to pH **10.5–12.40**,
with an editable target of **11.4**. Repeated charge limits default to **0–780 PSIg**.
The forecast uses the pH model selected in **Planning**, including its existing
Python fallback. Choose a model that supports NaOH/CO2 dose-based pH prediction.

**Suggest Endpoint** reports the predicted cycle interval inside specification,
the cycles to the selected target, and predicted pH after four and five charges.
It compares those results with the previous batch's observed four-to-five cycles;
that observation is not imposed on the calculation. Missing inputs or unresolved
model predictions produce an unavailable explanation. Pressure-based cycle counts
assume ideal-gas uptake and do not account for venting or leaks.

If the mapped pressure trace reaches the modeled target dose, the suggestion can
be confirmed using **Use Suggested Endpoint** after checking measured pH. Carbonate
headspace calibration uses the modeled pH-target demand; this is distinct from
100% stoichiometric conversion. A predicted endpoint is not a measured pH pass.
Identify the charge cycles in Cycle Analysis so calibration can sum each
temperature-corrected pressure decay while excluding recharge intervals.
Dashboard cycle results include only the calibrated interval and leave the
original Cycle Analysis measurements unchanged.


### Replay real cycles with measured CO2 and a pH anchor

Replay tracking is remembered within the current profile/batch. Run **Replay Plan on Real Cycles** once to start tracking; after adding new real-cycle data, use **Run Analysis** to continue. For example, replay after four cycles saves the charge recommended for cycle five. When cycle five is loaded and analyzed, Analysis shows its actual charge pressure, end pressure, and CO2 uptake against that saved recommendation, including differences, and saves guidance for cycle six if more CO2 is needed. Completed analysis values and replay timelines remain in the batch's saved history across application restarts. Repeating Analysis or Replay on the same observed cycles and inputs preserves the original issued recommendation. Changing recipe or calibration inputs before the next cycle arrives can issue revised guidance; the previous recommendation remains saved, and comparison uses the latest issued revision. If revised analysis indicates no additional CO2 is needed, the pending charge is withdrawn from current guidance and retained in history.

If earlier physical cycle records change or are no longer fully loaded, the affected recommendation is retained and marked as having changed source cycles instead of silently comparing against a different basis. A new batch starts with empty replay history. Running a new Planning scenario replaces the approved baseline and resets replay tracking, as before; run Replay again to start tracking against that new plan. Measured-consumption prompts occur only for an explicit replay, not each automatic continuation.

Enter the measured pH against its completed cycle (for example, cycle 4), set the target pH, and choose **Replay Plan on Real Cycles**. After Analysis completes, it asks whether you have a net mass of CO2 consumed over all imported cycles. Enter grams of reactor uptake, excluding vented or leaked gas and supply-line inventory. Declining or cancelling retains the current headspace.

An accepted mass fits an effective gas headspace using each actual peak/trough pressure (PSIg), its mean temperature, and the shared nonideal CO2 inventory model. Analysis shows the inferred liters, updates its total vessel volume by adding the liquid volume, and recomputes cycle inventories and outputs. The original Cycle Analysis measurements and frozen Planning baseline remain available. New cycle data invalidates the prior calibration.

Analysis shows the forward charge estimate under **CO2 required for target pH**: additional grams of CO2, full charges if necessary, and the final partial-charge pressure and drawdown pressure in PSIg. This also works with calculated or calibrated pH, without an entered measured-pH anchor. When target total and current uptake are available, their difference supplies the dose, using calibrated uptake when available. Missing target-total or uptake inputs produce an explanation instead of a pressure instruction. The pressure ceiling is the highest observed charge pressure; confirm that it remains available. An unavailable or unreachable model state produces an explanation instead of a pressure instruction. These are equilibrium-model estimates; verify pH before the final dose, particularly for a next-day measurement taken under different temperature or gas exposure. The saved Analysis PDF includes the charge recommendation and measured-mass calibration in its run notes.
### VDW and corrected uptake in Analysis

The charge-pressure recommendation uses the same remaining CO2 shown in dosing
guidance: target total minus current uptake (corrected uptake when available,
otherwise VDW uptake). For example, a displayed remainder of 126.24 g is the
mass passed to the pressure solver. The pH anchor is not independently inverted
into a second, conflicting dose. Full charges and the final partial charge sum
to that remainder, using the configured headspace, temperature and observed
pressure limits. If the target total or uptake is unavailable, the charge plan
reports that missing information instead of substituting another dose basis.

Analysis keeps imported VDW uptake and pH-calibrated uptake as separate cases.
The cycle timeline shows adjacent **VDW: consumption / pH / speciation** and
**Corrected: consumption / pH / speciation** columns. Each case uses its own
CO2 inventory for cumulative consumption, calculated pH and carbonate/bicarbonate
fractions. The summary and PDF notes retain both cases. These estimates describe
the same gas uptake and are never added together. Without a valid correction,
the corrected case is shown as unavailable.

With the focused NaOH–CO2 Pitzer model selected for both Analysis models,
carbonate-cycle saturation diagnostics use the finite calculated aqueous state.
The nahcolite (NaHCO3) diagnostic is Q/K from ion activities and the selected
database's 25 °C phase constant. Estimated salt solids remain separate from
this diagnostic; they are not a full precipitation-equilibrium calculation.
Sodium-equivalent bookkeeping mass is not treated as charged bicarbonate.

Real-cycle replay accepts measured subatmospheric gauge endpoints while their
absolute pressure remains positive. For example, a 689.3 to −1.9 PSIg cycle is
included in the optional consumed-CO2 headspace fit without clamping its endpoint.
Planning pressure-entry limits remain unchanged.


### Measured pH anchors and uptake

Analysis learns a pH response from the entered cycle/pH anchors at the supplied cumulative CO2 uptake. It preserves that uptake: pH anchors do not rescale measured gas mass. Between anchors, it interpolates measured pH against cumulative CO2 moles; beyond the measured range it uses the chemistry model with the nearest measured-minus-model pH difference. The uncalibrated chemistry remains available as a separate diagnostic. Calibrated fractions are pH-based estimates, not a new equilibrium species solve.

With anchor learning enabled, the latest response is saved and reused by Planning for the same pH model, NaOH mass, solution volume and temperature. Planning uses the response during target-pH dose solving, including partial charges. Changing those chemistry inputs prevents reuse; resetting the owning profile's learning clears its saved response. Recompute Analysis after editing anchors to update the learned response. Matching entered anchors is a calibration result; accuracy outside the measured range still needs subsequent measurements.


Completed Analysis runs with measured CO2 mass and at least two pH anchors are retained as separate verified references when the last anchor reaches the target. A compatible verified reference takes precedence over the latest response from an incomplete run. Planning matches NaOH/water charge and gas molar mass (1%), nominal vessel volume when recorded (1%), and baseline temperature (5 C). Workspace profile and pH model names do not prevent reuse of physical observations. A different estimated solution volume alone does not discard a matching recipe's measurements.

Planning uses the verified effective gas volume inferred from measured mass, the selected gas molar mass (including 13CO2), and the reference's per-cycle temperatures shifted by any baseline temperature difference. It sums each planned pressure-drop inventory, then solves the final partial dose and pressure against the same learned pH response. The output identifies its verified reference. Predictions therefore depend on the planned pressure schedule and expected temperatures; a fractional cycle is relative to its scheduled full charge.

**Shared Chemistry Models** and **Shared Batch & Model Inputs** sit above the Planning, Analysis, and Reprocessing tabs. Select the speciation model there; leave “Use same model for speciation and predicted pH” checked unless you deliberately want a separate pH model. Changes apply to new runs in every workflow. Completed results and frozen Planning references retain their original model choices.

The shared speciation model, separate predicted-pH model (if selected), and linking checkbox are remembered per profile/batch. Starting a valid Planning or Analysis run records that selection in the active batch, without requiring **Save batch**. Switching batches or reopening the profile restores its saved selection. Older batches whose workflow defaults disagree with the saved solver model restore the solver model, rather than replacing it with a default. A model that is no longer installed uses the normal available-model fallback.

Enter NaOH mass, water mass, final solution volume, temperature, vessel volume, and headspace inputs in the shared panel. Analysis reads the entered water mass when importing cycle data; it does not require a separate hidden water entry. In carbonate mode, water mass and final solution volume remain independently editable: water grams describe solvent, while solution liters include dissolved material. Workflow temperature-source controls still choose manual temperature or a measured trace.

The shared CO₂ molar-mass entry also uses the Cycle Analysis gas variable. Ordinary CO₂ is 44.0095 g/mol; ¹³CO₂ is approximately 45.002 g/mol. A verified ¹³CO₂ reference is intentionally not applied to an ordinary-CO₂ batch. Planning identifies the reference it used, or reports a model-only forecast when no reference matches. To compare against an earlier run, match the gas identity, NaOH/water masses, vessel volume, temperature, charge-pressure schedule, target pH, and learning setting—not just the number of cycles. A matching verified five-charge run can yield four full charges followed by a fifth partial; unrelated recipes are not forced to that count.

Operator-confirmed references are restored from `verified_ph_reference_runs.json` at startup, separately from transient settings and imported traces. Resetting a learned response does not erase this confirmed experiment library. The confirmed reference preserves the saved pressure order (730, 689.3, 664.4, 480.8, 721.6 PSIg), 656.9 g of 13CO2, pH 13.01 after charge 4 and pH 11.21 after charge 5. Under that planned pressure sequence, the pH 11.4 endpoint is approximately 639.99 g and 4.90 scheduled cycles. Interpolation is an estimate between two measured endpoints, not a new measurement.


## Batches within a production profile

A profile represents a production job. Use the **Batch** selector in **Data ? Current Workspace Profile** to keep multiple production batches inside that job. Existing profiles become a first batch using their recorded batch number, or ?Batch 1? if none was recorded.

- **New batch** saves the current batch and creates a named workspace. Plot and chemistry setup are inherited; workbook selection, column mappings, identified cycles, measured pH anchors and Analysis results start empty. Load the new batch?s workbook and sheets normally.
- Selecting another batch saves the outgoing workspace automatically and restores the selected batch?s workbook references, sheets, columns, plots, cycle edits, chemistry inputs, model choices and latest Analysis result. Wait for loading or analysis to finish before switching.
- Startup/profile restore stages the saved sheet mode, included-sheet order and column mappings before loading worksheet data. Each included worksheet is loaded once for the finalized stitch; normal interactive mode changes retain immediate loading.
- **Save batch** saves immediately. **Rename** changes the batch name and identifier. Closing the app and loading another profile also save the current batch through the workspace autosave path.
- **Compare batches** selects two batches from the same job and opens the existing Compare workspace. Each side uses that batch?s saved data and settings. Marker corrections saved from Compare belong to the selected batch, even when another batch is active.
- **Analysis runs** shows the active batch?s retained result envelopes and save timestamps. The latest result remains the one restored into Analysis; earlier distinct successful results remain available in this read-only audit view.

Batch workspaces are stored together in the profile JSON and travel with profile import/export. Workbook data stays in the source files: keep those files available, or relink them when prompted. Batch saving always retains workbook paths. Existing profile tools and Ledger readers continue to see the active batch. No application version change is required.


### Replay-derived reaction values and gas headspace

After **Replay (real conditions)**, accept measured CO? consumption and enter the net mass consumed across the input cycles. The **Calculated Values for input reaction.** tile sits directly beneath Analysis?s **Target pH Controls**. It shows calculated gas headspace, liquid reaction volume, inferred total vessel volume, measured CO? consumption, calculated consumed moles, input cycle count, and average consumption per cycle. It uses the accepted calibration and clears when its workspace is cleared.

An accepted calibration replaces **Plot Settings ? Gas Model (Van der Waals) ? Gas Headspace Volume (L)** automatically and saves that value with the batch?s plot settings. This field contains gas headspace only. Analysis?s total vessel volume remains liquid volume plus effective gas headspace. Canceling the mass prompt or entering invalid calibration data leaves the gas setting unchanged. Rendering the tile does not override a later manual volume edit or rerun a solver.


### Cycle Speciation Timeline axis ranges

When the planning cycle timeline is opened in a new tab, choose **Plot Settings** and use **Timeline Axis Ranges** to set minimum and maximum values for the shared cycle x-axis, species percentage, Equilibrium / Corrected / Reference pH, and cycle CO2 uptake (g). Leave either field blank to retain its automatic/default bound. Choose Apply to save the ranges and refresh the plot; the same ranges are used in previews and exports. Entries must be finite numbers, and an entered minimum must be smaller than an entered maximum. If one bound crosses the default opposite bound, enter both bounds to define the desired range.


### Cycle Speciation Timeline new-tab layout and saving

In the timeline tab, select **SVG** beside **Save As** to write an SVG; select additional formats to save PNG/JPEG/SVG together under the same base filename. JPEG uses the configured export DPI and a `.jpeg` extension. Previously saved PDF selections in these controls become JPEG selections. Timeline exports show progress while the figure is built and written, and report export preparation errors.

Move legends and Plot Elements in **Plot Preview**, then close the preview to transfer edits to the timeline display and its generated tab. Closing preserves manual legend placement after element-driven refreshes. Use **Layout Wizard** to check and correct excess whitespace; generated timeline tabs, their previews, and rebuilt exports allow measured local bottom and side margin corrections without rewriting saved margins. The combined triple axis workflow is unchanged.

With the current Cycle Timeline Plot Preview open, timeline PNG/PDF/SVG export uses that preview's axes, Plot Elements, and legend positions without rerunning margin compaction or automatic legend anchoring. Rebuilt exports still receive normal layout preparation when no matching current preview is available.

### Fresh runs and live charge-plan progress

A new profile starts a fresh run: chemistry inputs, measured observations, cycle markers, processing drafts, run results and learned calibration are reset. A new batch keeps reusable recipe quantities and model choices but starts without the outgoing run's observations, results or reference learning. Saved batches retain their own calibration and analysis state.

The **Charge plan** above **Planning Actions** lists cycle charge pressure, drawdown pressure and CO2 mass, identifies the **GUARD** checkpoint, and shows completed measured cycles with green checkmarks. Run Planning once, then assign all desired peaks and troughs in Cycle Analysis. Marker edits update only the local cycle summary and plots; they do not run Planning or Analysis. When ready, expand the Cycle Analysis advanced controls and choose **Send to Advanced Speciation & Equilibrium Engine** to send the complete current cycle set and run Analysis. That explicit handoff also refreshes an existing Planning scenario: the measured peaks replace the corresponding entries in **Available charge pressures**, future entries are retained, and Planning recalculates with actual completed-cycle peak/trough pressures and temperatures. Recalculation runs in the background; stale results from an outgoing run are discarded. These explicit updates preserve the original plan used for comparison.

After any completed cycle, use **Enter cycle pH / verified CO2 consumption** in Planning. Run Planning and load the completed Cycle Analysis data first. The dialog identifies the latest imported completed cycle: enter equilibrated solution pH after that cycle, or cumulative verified net CO2 consumption in grams over all imported completed cycles, not just the last cycle's uptake. Repeat after subsequent cycles as measurements become available. The guard checkpoint still offers an automatic reminder. Solution pH updates remaining-dose pressure recommendations through the existing pH continuation solver; verified net uptake recalibrates effective gas headspace from the measured pressure/temperature history and triggers replanning. Cancel preserves the current guidance. Exclude leaks, vented gas and supply-line inventory from a net-uptake measurement. Recheck equilibrated pH before the endpoint dose: calculation digits do not establish instrument accuracy or process precision.

Endpoint-pH fields share one value across workflows and the Reaction Dashboard. Measured pH inputs, initial guesses and speciation-plot pH remain distinct because they describe different quantities. Literal `{Batch}` in plot/title templates expands to the active batch name when rendered or exported; templates remain editable.

Workflow tiles reflow using their actual minimum widths. Wide controls remain reachable through horizontal scrolling on narrower windows; the notebook height follows the reflowed content. Inputs excluded by the selected model, inactive carbonate controls, manual temperature when a mapped trace is selected, and overridden pressure controls are disabled while retaining their values.


### Planning results in Batch sub-profiles

A completed Planning scenario is saved automatically to the active Batch in an existing saved profile. Saving the profile also includes the accepted Planning output and live continuation state. Reopening that Batch restores its saved Planning timeline and charge-plan output without rerunning the scenario. Each Batch retains its own plan. Profiles saved before this support was added need one successful Planning run to populate the saved output. Changing assumptions requires a new Planning run to update the accepted plan.

After reopening a saved plan, **Enter cycle pH / verified CO2 consumption** remains available once measured cycles are loaded. The measurement updates guidance using the saved scenario's chemistry inputs, including its temperature and solution volume.

### Cycle transfer target consistency

After sending cycles to Advanced Speciation & Equilibrium, each identified cycle
appears once in the timeline even when workflow refreshes overlap. For the NaOH–CO2
Pitzer model, Analysis computes the CO2 target using the same finite-inventory
model as its calculated pH and the selected gas molar mass, including 13CO2.
“Target total” includes CO2 already absorbed; “remaining” is the additional amount.
The dosing preview follows the same model. Restart and resend cycles after this
fix to refresh previously cached results.



### Shared Analysis and Planning charge progress

For an ongoing run, Planning retains the imported cycles' accepted CO2 uptake
and uses the latest measured trough for listed future charges. Fresh scenarios
without completed cycles retain the 0 PSIg trough. The final charge is solved
from the required gas inventory; a negative measured trough is supported by the
same native/Python pressure solvers used in Analysis.

Both tabs display the shared charge plan and cycle tiles, including completed
cycles, recorded CO2 amounts and planned doses. An accepted Analysis charge
recommendation refreshes both displays. The cycle pH / verified consumption
action is available in either tab and uses the same measurement workflow.
Existing saved results must be recalculated after restarting to replace old
pressure assumptions. Pressure display digits do not imply measurement accuracy.


### Cycle Timeline starting conditions and fixed legend

The timeline plot includes **Cycle 0** when the accepted simulation contains its
initial chemistry snapshot. This point shows the sodium inventory and selected
model pH before cycle uptake. Its cycle uptake is zero; completed-cycle counts,
reaction totals, and forensic comparisons continue to use the real cycles only.
Re-run an older saved simulation to capture initial conditions if its plot still
starts at Cycle 1. Display, generated tabs, preview, and export use the same
plot-only baseline. Explicit axis bounds and Trace Start filters still apply.

Selecting **Center bottom legend below x-axis label (fixed)** keeps the bottom
legend centered and fixed after layout solves and resizing. Layout health checks
its presence and visibility as well as label/tick clearance, clipping, and lower
whitespace. A hidden or detached expected legend is restored. Fixed legends use
their own placement path rather than the ordinary in-subplot fallback or wide
legend anchor probing. Profile margins remain saved settings; required safety
space is measured locally for the active figure.


Fixed bottom timeline legends remain centered on the destination plot when
synchronizing between the display and preview, even when their canvas sizes
are different. Preview lower whitespace is compacted locally without changing
saved profile margins. The fixed legend respects the Layout Wizard's selected
legend-to-label gap and maximum bottom whitespace.

The preview Layout Wizard follows the current preview figure after Autofix or
Apply to Settings rebuilds it. Subsequent actions inspect and redraw that visible
figure; preview legend callbacks remain independent of generated-tab callbacks.


Cycle Timeline PNG, PDF, and SVG exports preserve the complete fixed bottom
legend when saving an open preview or rebuilding without a preview. Export
resolution changes preserve the preview layout and page dimensions.


Startup and profile restoration silently respect disabled automatic axis
ranges. Explicit Refresh Axis Ranges actions still explain when all axes are
locked; the saved preferences and range values are unchanged by startup.


### Advanced plot layout and X-axis types

Advanced plot tabs use **Layout Wizard** to fit native subplot labels, legends, facets, and colorbars to the current canvas. Layout checks reclaim excess margins without moving axis-local legend anchors. Display resizing and export profile application use the same advanced subplot fitting path. If the canvas is too small, the wizard reports unresolved clipping.

Numeric X columns, including numbers stored as text, use numeric ticks (for example, titrant volume in mL). Datetime columns and consistently parseable date strings use date ticks. Other text and mixed categories retain their original labels; numeric X values are never interpreted as nanoseconds since 1970.

Matplotlib 3.10.9 or newer is required to avoid the upstream Agg text-coordinate binding warning that can report integer pixel positions as floats. This fix does not round or truncate scientific X values. Restart the application after updating Matplotlib so its compiled renderer is reloaded.

### Advanced Plot Wizard text and tick settings

The inspector has Global, Text & Ticks, and Layer tabs. Text & Ticks controls title, suptitle, X/Y tick labels, X/Y axis labels, and legend text sizes in points. Y sizes apply to both left and right axes. Blank sizes retain automatic defaults.

Set major and minor tick intervals independently for X, left Y, and right Y. Intervals use the plotted axis units: date axes use days and category axes use category positions. Blank intervals retain automatic spacing; entered sizes and intervals must be positive finite numbers. The Draggable legend checkbox enables moving the legend with the mouse in the plot.

These settings are stored with recipes and used by preview, rendered plots, refresh, and exports. The suptitle appears above the plot title; layout fitting reserves space for both. Both headings share the horizontal center of the first plot axes, including after resizing or layout fitting. For faceted plots, this is the first panel, where the plot title appears.

The wizard also remembers its latest inputs automatically, including global fields, layer order and settings, metric selections, and unfinished entries. Closing and reopening restores the draft without requiring a named recipe or a rendered plot. Save the current profile through Profiles to include this draft in its JSON; loading that profile restores its own draft. Switching profiles closes the old wizard so its controls cannot overwrite the newly loaded profile. Editing an existing plot or explicitly choosing a recipe still loads that plot or recipe.

Text & Ticks edits also become application defaults for profiles without a saved wizard draft, including newly created profiles. This covers text sizes, major/minor tick intervals, and the draggable-legend option. Saved profile drafts retain their own values; loading one does not replace these shared defaults. Blank entries remain automatic. These defaults use the normal settings save mechanism; no separate recipe save is needed.

Advanced plot metric discovery and X-axis date conversion use explicit per-value date parsing, avoiding pandas format-inference warnings when probing comments or category text. Numeric X values retain priority; X columns containing non-date categories retain their labels. Date strings may use mixed formats; ambiguous dates follow pandas month-first defaults.

### Profile placeholders in rendered text

Use `{Batch}` and `{Project}` in any plotted text field to insert the active profile Batch # and Project #. This applies globally to plot families, titles, suptitles, axis labels, tick labels, legends, annotations, and table text, including previews and PNG/PDF/SVG exports. Substitution happens before text is measured for layout. Saved field and recipe templates keep their placeholders for reuse with other profiles; refresh or rerender after switching profiles. Unknown placeholders remain literal. An unset batch retains the existing `Batch 1` fallback; an unset project produces empty text.


### Inspecting profile inputs and using text commands

Click a profile name in **Process Profiles** to open its saved active-batch input summary. Values are read-only; inspecting a profile does not load it or change the current workspace. Missing fields in older profiles display ?Not recorded.? Close the popup to return to the profile actions.

The popup lists the corresponding case-sensitive text commands: `{Project}`, `{Batch}`, `{Item}`, `{Suptitle}`, `{Gas}`, `{VesselVolume}`, `{VdwA}`, `{VdwB}`, `{GasMolarMass}`, `{StartingMaterial}`, `{StartingMolarMass}`, `{StartingMass}`, and `{StoichRatio}`. Use these wherever existing `{Batch}` and `{Project}` text commands are supported, including plot titles, labels, annotations, and exported figure text. Values come from the applied active workspace; load the desired profile/batch first. Units appear beside the fields in the popup. Unset inputs expand to empty text, except `{Batch}`, which retains the `Batch 1` default. Unknown commands and braces within inserted values remain literal. Gas preset and van der Waals constants are retained in newly saved profile snapshots; older snapshots cannot recover values they never stored.
