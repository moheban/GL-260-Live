# Cycle Timeline fixed legend and Cycle 0 validation

The owning layout-health fallback treated the fixed centered legend like an
ordinary legend and moved it inside the lower subplot. A separate whitespace
reclaim path could also convert it to a wide legend. Generated fixed legends
now compact surplus bottom space directly from their measured floor, avoiding
residual whitespace after bounded generic correction passes. Measured safety margins
were not synchronized with the layout manager baseline, allowing a subsequent
solve to undo the reserved space.

The shared legend builder now records the expected fixed legend and its host on
the figure. Health restores a hidden or detached expected artist, reports missing
legends explicitly, checks horizontal as well as vertical clipping, and retains
the fixed placement policy through corrections. Every timeline layout solve
repositions a fixed legend against the final x-label geometry. Measurement draws
are guarded against reentrancy, and safety margin increases update the manager
baseline. Successful health passes clear issues from earlier passes. Existing
profile authority remains intact; generated figures permit local whitespace
correction without changing saved settings.

The cycle simulator captures zero-uptake chemistry separately from completed
cycles, using existing selected-model and native/Python ledger paths. The initial
snapshot is carried as first-row metadata through normalization and persistence.
Display and export prepend it only when constructing plot arrays. Later measured
pH anchors do not modify the initial snapshot. Old saved results without this
metadata need recomputation; no initial pH is fabricated from the first cycle.
Python and Rust normalization preserve explicit Cycle 0. The Python wrapper also
preserves it with older installed extensions.

## Focused checks

Commands executed from the repository root:

- `.\.venv-314t\Scripts\python.exe -m pytest tests/test_timeline_fixed_legend.py -q --tb=short`
- `.\.venv-314t\Scripts\python.exe -m pytest tests/test_timeline_fixed_legend.py -k existing_legend_modes -q --tb=short`

The focused checks cover one/two rows in display/export modes, hidden/removed
legend recovery, resize placement, lower whitespace, zero-uptake sodium inventory,
unchanged completed-cycle counts and uptake totals, metadata normalization,
idempotent Cycle 0 insertion, and selected-model native/Python fallback agreement.
Existing harnesses cover fixed-center mode and ordinary wide display/export modes.
The legacy export harness omits the current y-range helper; the test adapter binds
that actual production method, matching the existing tab-parity test adapter,
without changing any geometry expectations.

## Scoped static checks

The temporary `.tmp_patch_validation` directory held only extracted modified
blocks and their directly necessary syntax wrappers. Wrappers supply a function
and loop for standalone return/break statements; `locals()` prevents extraction
from introducing spurious unused-local diagnostics. Only patched regions were
formatted and pasted back. All changed owning functions have docstrings; the new
Rust documentation describes inputs, output, side effects and error propagation.

Exact final static command forms:

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation/patch_*.py .tmp_patch_validation/*_exact.py .tmp_patch_validation/render_insertions.py tests/test_timeline_fixed_legend.py`
- `ruff format --target-version py312 --check .tmp_patch_validation/patch_*.py .tmp_patch_validation/*_exact.py .tmp_patch_validation/render_insertions.py tests/test_timeline_fixed_legend.py`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation/patch_*.py .tmp_patch_validation/*_exact.py .tmp_patch_validation/render_insertions.py tests/test_timeline_fixed_legend.py`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- `rustfmt --edition 2024 --check .tmp_patch_validation/patched.rs`

Python `compile(block, name, "exec")` checked every extracted region and the new
test file. Scope: initial snapshot capture/attachment, plot-only baseline adapter,
Cycle 0 normalizer guards, fixed-legend expectation, presence restoration and audit,
fixed correction routing, whitespace guard, clipping guard, final-issue clearing,
post-solve placement, and the measured fixed-placement method. Rust formatting
used the changed Cycle 0 conditional in minimal loop/function context.

Cargo preflight resolved `C:\Users\mmoheban\.cargo\bin\cargo.exe`, returned
`cargo 1.93.1 (083ac5135 2025-12-15)`, and confirmed that executable exists.
`cargo check --manifest-path rust_ext/Cargo.toml --quiet` could not compile
build-script dependencies because the MSVC linker `link.exe` was unavailable.
Visual Studio Installer discovery found no usable C++ Build Tools installation.
The Rust extension was not rebuilt; installed-extension compatibility and forced
Python fallback were validated instead. Live desktop interaction and the broader
application suite were not exercised. No version or Git actions were performed.


The final scoped Python lint, formatting, import-hygiene, full-entry F821, patched
syntax, docstring and Rust-fragment formatting checks passed. Temporary patch-lint
and search artifacts were removed, and their absence was verified. Intermediate
failures exposed the owning fixed-legend whitespace correction and the documented
legacy harness dependency; production and test adapters were corrected before
final validation.

Final complete focused suite: **8 passed in 28.60 seconds**. The separate
installed-native compatibility and adapted legacy subset also passed (4 cases).
