# Fixed timeline legend: export renderer availability

A fresh Matplotlib `Figure` owns `FigureCanvasBase`, not `None`. That placeholder
has no `get_renderer`. Fixed legend placement only installed Agg for a missing
canvas, then suppressed the placeholder's renderer error and returned without
replacing the initial `(0.5, -0.46)` legend anchor. Attaching Tk later repaired
preview placement, while a headless export could serialize the unrepaired figure.
The shared preview-preservation policy then correctly skipped further reflow,
which exposed the earlier missed placement rather than repairing it.

A minimal reproduction executed the actual production placement method on a new
Figure with export bottom margin 0.184 and the production initial legend anchor.
The canvas remained FigureCanvasBase; measuring afterward with Agg showed the
legend bottom at **-0.01012858 of page height**, outside the saved page.
A separate already-attached Agg control saved successfully at 1,200 DPI, confirming
that resolution alone did not explain the defect.

The owning `_position_cycle_timeline_centered_bottom_legend` now tests renderer
capability rather than only `canvas is None`. A non-rendering placeholder receives
Agg before measurement. Live Tk/Agg canvases remain attached; no export-only
margin offsets, tight crops, or pixel corrections are introduced.

## Validation

The actual export command is:

`.\.venv-314t\Scripts\python.exe -m pytest tests/test_timeline_export_dpi.py -x -q -s --tb=short`

Six cases cover PNG/PDF/SVG for both attached live-preview and initially headless
rebuilt Figures. Each starts with the real initial fixed-legend anchor and runs
the production placement method, export source resolver, preparation boundary and
dedicated file writer. PNG output is 13,200 by 10,200 pixels at 1,200 DPI. The
saving draw records full legend and page bounds with the actual renderer; every
legend must fit entirely within the page. Saved PNG dimensions and a white bottom
edge strip are checked from the actual file. Preview canvas identity, DPI and
subplot geometry must be preserved after saving. Font/axis labels use a six-entry,
one-row lower legend with multiline labels and twin axes.

The root reproduction and patched function syntax used Python `compile()` on the
extracted production method, with docstrings inspected via `ast.get_docstring`.
Only that modified method and the new test file were linted/formatted. Commands:

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_timeline_export_dpi.py`
- `ruff format --target-version py312 --check .tmp_patch_validation tests/test_timeline_export_dpi.py`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_timeline_export_dpi.py`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

This is a UI/Matplotlib renderer lifecycle change; Rust-core expansion and builds
are inapplicable. No version or Git actions were performed. Automated file-writing
checks do not exercise the live desktop dialogs.


Final result: **6 passed in 166.85 seconds**. The two PNG cases produced expected
Pillow size warnings because each known generated image contains 134,640,000
pixels; both pixel checks completed successfully. No tests or expectations were
weakened to suppress the warnings.

At the actual PNG saving renderer, the complete legend bottom was 126.146 pixels
above the page edge (about 7.57 points). PDF and SVG measured about 7.58 points.
The rebuilt and live PNG bounds matched exactly. A downsampled inspection copy
of the saved rebuilt PNG was viewed and confirmed that the full six-entry legend
and its lower frame are visible. This was an inspection of the written file,
not a separately rebuilt preview.

All scoped static checks passed. The temporary lint/inspection directory was
removed and absence verified before handoff.
