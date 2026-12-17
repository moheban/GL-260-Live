# Combined cycle legend proportional resizing

2026-12-17 — BUG FIX MODE. UI-only change; no Rust, version, or git actions.

Cycle legends previously exposed only Matplotlib's move gesture. The shared
draggable helper now installs a controller for tagged Combined cycle legends:
corners scale the complete legend, and interior dragging retains native movement.
Rounded frame corners use rectangular hit testing. Existing locks and snapped
layouts retain their restrictions. Each trace's scale is saved and restored by
the shared styling path used for refresh and export.

Uniform scaling includes text, title, handles, frame, and packing measurements.
Text-area layout measures detached text at its original font size and scales the
result. Absolute base font sizes avoid FreeType metric changes after a floating
point shrink/restore round trip. The opposite corner remains fixed.

## Validation

All six cases in `tests/test_combined_legend_resize.py` passed: shrinking and
enlarging from four corners with relative aspect tolerance 1e-9, fixed opposite
corners, click-only releases, ordinary movement, lock handling, malformed saved
sizes, repeated styling, SVG export, TkAgg painting, and rebuilt-legend sizing.
The final combined invocation took 264.18 seconds; 254.56 seconds were application
compilation/import setup, and the slowest test body took 1.19 seconds.

The additional display-completion test initially passed during investigation.
In the final combined invocation it failed when opening a second Tk root because
Tk reported that its `ttk/fonts.tcl` file could not be read. `Test-Path` confirmed
the reported file exists. The fresh-process rerun passed in 12.33 seconds,
including 10.55 seconds of application setup. All seven focused cases therefore
passed across the final resize run and the isolated completion rerun; the
second-root Tk initialization failure was not reproducible in a fresh process.

Final patched syntax, function docstrings, scoped lint, formatting, import hygiene,
and entry-file undefined-variable checks passed. The temporary `patched.py`
contained only the two new classes, two new helpers, modified draggable helper,
shared sizing function, Combined press callback, and added imports. The new test
file was checked in full because all of its code belongs to this change.

Commands run from the repository root:

```powershell
.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q tests/test_combined_legend_resize.py tests/test_combined_render_completion.py::test_combined_install_paints_after_elements --tb=short --durations=2
.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q tests/test_combined_render_completion.py::test_combined_install_paints_after_elements --tb=short --durations=1
.\.venv-314t\Scripts\python.exe -c "import ast; from pathlib import Path; paths=[Path('.tmp_patch_validation/patched.py'),Path('tests/test_combined_legend_resize.py')]; [compile(p.read_text(encoding='utf-8'),str(p),'exec') for p in paths]; assert all(ast.get_docstring(n) for p in paths for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))) if isinstance(n,ast.FunctionDef)); print('Patched syntax/docstrings: PASS')"
.\.venv-314t\Scripts\ruff.exe check --target-version py312 --ignore F821 .tmp_patch_validation/patched.py tests/test_combined_legend_resize.py
.\.venv-314t\Scripts\ruff.exe format --target-version py312 --check .tmp_patch_validation/patched.py tests/test_combined_legend_resize.py
.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select E9,F401,F811 .tmp_patch_validation/patched.py tests/test_combined_legend_resize.py
.\.venv-314t\Scripts\ruff.exe check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
.\.venv-314t\Scripts\python.exe "scripts/build_user_manual.py"
.\.venv-314t\Scripts\python.exe "scripts/build_user_manual.py" --check
```

The manual build and consistency check passed. Temporary snippets must be
regenerated from the named patched regions before rerunning their commands;
they are removed at handoff. The GIL was enabled for the final integration runs
to reduce local resource contention. An earlier overlapping run was stopped.
An isolated execution of the production controller also verified eight
shrink/enlarge gestures with aspect and anchor errors below 1e-8 and 1e-6,
respectively. No broad regression suite or production workbook run was performed;
the change is restricted to legend interaction and rendering.

Suggested commit message: Added proportional corner resizing for Combined cycle legends.
