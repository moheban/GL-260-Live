# Timeline centering and preview Layout Wizard refresh

The shared legend transfer converted every legend into a copied axes-relative
lower-left location. A fixed legend therefore lost centering when its destination
canvas had a different size. Fixed target legends now use measured target-axis
centering; ordinary manually placed legends retain the existing transfer behavior.

The preview wizard retained the Figure/Canvas captured at launch after settings
application rebuilt that preview. The check path now retargets timeline preview
target dictionaries to the live Figure/Canvas. Autofix also checks/redraws a
replacement created by its persistence phase; Apply's existing post-persistence
check uses the same retargeting. Preview checks register preview tracking rather
than replacing the generated tab's tracking reference.

Preview presentation figures are marked before lower-band measurement. The
measured fixed-placement routine compacts preview whitespace as well as generated
tab whitespace, and consumes the same figure-local gap/whitespace thresholds as
layout health. This prevents wizard values from being reset to fixed defaults.
Saved profile margins and ordinary manual legend positions are preserved.

A focused 18-point-gap/12-point-whitespace reproduction also exposed a final-pass
ordering problem: later margin and horizontal corrections invalidated the earlier
fixed-legend measurement. The final health boundary now places the fixed legend
again and remeasures its label/tick gap, clipping and lower whitespace. It replaces
only those final fixed-legend findings, preserves other audit issues, and records
the final gap/whitespace metrics. This applies to tagged fixed legends even on
legacy figures without the newer expected-legend metadata.

## Checks

Focused behavior command:

`.\.venv-314t\Scripts\python.exe -m pytest tests/test_timeline_layout_refresh.py tests/test_timeline_fixed_legend.py -k "not existing_legend_modes and not cycle_zero" -x -q --tb=short`

Scope: repeated transfers between 17-inch display and 11-inch preview canvases,
ordinary top legend preservation, fixed drag policy, preview compaction with an
18-point legend gap and 12-point whitespace limit, current-preview check/redraw
routing, preview-specific tracking, actual nested Autofix/Apply callbacks through
repeated Figure replacements, and existing one/two-row display/export checks.
The callbacks execute real extracted production bodies; settings/rebuild edges
are isolated. Renderer checks use real Matplotlib Agg figures.

Only modified methods/callbacks and inserted blocks were extracted to the
temporary `.tmp_patch_validation` directory. They passed Python `compile()` and
owning-function docstring inspection. Exact static command forms:

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_timeline_layout_refresh.py`
- `ruff format --target-version py312 --check .tmp_patch_validation tests/test_timeline_layout_refresh.py`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_timeline_layout_refresh.py`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Extracted scope: `_transfer_plot_legend_positions`,
`_retarget_layout_health_wizard_previews`,
`_position_cycle_timeline_centered_bottom_legend`,
`_layout_health_finalize_fixed_timeline_legend`, `_autofix_now`, the final health
placement call, the fixed
legend policy block in `layout_health_autofix`, live target/check registration
blocks in `_run_layout_health_wizard_check`, and the preview policy marker in
`_build_cycle_timeline_presentation_figure`. Existing outer methods retain their
purpose/input/output/side-effect/error documentation; new indirect routing is
commented. No full-file formatting or lint other than the required F821 check ran.

This is a UI-only change, exempt from Rust-core changes and builds. No version
or Git actions were performed. Live desktop interaction is not covered by Agg
and extracted-callback validation.


Final scoped Python syntax, docstrings, lint, formatting, import hygiene and
full-entry F821 checks passed. All temporary patch-lint artifacts were removed;
`Test-Path -LiteralPath .tmp_patch_validation` returned `False`. The final preview
spacing check now verifies both actual renderer geometry and the final health
report's measured gap, including the absence of a stale whitespace finding.

Final focused result: **9 passed, 4 deselected in 120.97 seconds**. Deselected
cases concern existing wide modes and Cycle 0 chemistry outside this UI patch.
