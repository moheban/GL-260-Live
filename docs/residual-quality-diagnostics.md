# Residual and quality analytics

The comparison pipeline preserves Planning bicarbonate/carbonate fractions during
trace normalization and construction. Restored dashboards can recover those
channels from their own stored raw reference rows; they do not substitute a newly
edited Planning baseline. The legacy repair is cached in memory for that accepted
dashboard. Chemistry equations and predicted pH values are unchanged.

## Diagnostic meanings

| Diagnostic | Meaning |
| --- | --- |
| Reference coverage | Actual cumulative uptake is inside/outside the stored reference uptake domain, independently of missing pH/species channels. Missing coordinates are unavailable. |
| Reference completeness | Aligned pH, bicarbonate and carbonate reference values are complete or missing. |
| Residual severity | Absolute CO2-aligned pH difference: Good <=0.15, Watch <=0.40, High >0.40. Missing pH comparisons are Unavailable. These are application thresholds, not experimental acceptance limits. |
| Provenance | Calculated and calibrated trajectories, calibration measurements, explicitly independent measurements, or measurements with unverified independence. |

A stored initial-condition snapshot extends interpolation to Cycle 0. Separate
real-cycle arrays preserve cycle-aligned comparisons, completed-cycle counts,
cycle doses and forecasts. An absent snapshot is not reconstructed. Interpolation
requires a stored exact value or two valid bounding channel values; it never
extrapolates or replaces an interior missing endpoint with the nearest value.

Signed residuals are actual minus reference. Cycle-aligned and uptake-aligned
statistics are reported separately, with valid/excluded counts, absolute MAE,
signed mean bias, absolute P90 and maximum. P90 retains the existing nearest-sample
index convention. Missing values never enter statistics as zero. A descriptive
sustained offset requires at least three consecutive same-sign differences above
0.15 pH; gaps break the run. This is not a statistical significance test.

Calculated-versus-calculated agreement is a trajectory comparison, not evidence
of model accuracy against measurements. Calibration-anchor measurements are
identified as non-independent. Other observations are not assumed independent
without explicit provenance. Measurement-uncertainty acceptance limits remain
future work requiring measured uncertainty information.

## Validation on November 13, 2026

Read-only replay of the accepted seven-cycle result, using both the completed
Planning baseline and the dashboard's restored reference rows, agreed:

- CO2 residuals: **4 Good, 1 Watch, 1 High, 1 Unavailable**.
- Coverage: 6 in range, 1 outside; aligned reference channels complete for 6.
- Cycle 1 stays outside because this historical baseline has no initial snapshot.
- All seven pH channels are calculated trajectories; cycle-aligned MAE is zero.
- Six valid CO2 comparisons, one excluded; MAE 0.344531 pH, signed bias -0.344531
  pH, maximum absolute difference 1.683744 pH.
- Settings file SHA-256 was unchanged after replay.

Focused behavioral commands (11 passing checks across the two invocations):

```powershell
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_residual_quality.py tests/test_analysis_without_anchor.py
.\.venv-314t\Scripts\python.exe -m pytest -q tests/test_residual_quality.py::test_dense_analytics_repairs_legacy_channels_and_labels
```

The first invocation collected the initial five residual tests plus five existing
Analysis worker cases and passed all ten. The subsequent real analytics-refresh
test passed separately. Checks cover stored Cycle 0, missing snapshots/channels,
invalid-coordinate pairing, signed statistics, provenance, incompatible/unavailable
native fallback, signed chart gaps/single points, and restored analytics widgets.
Broader suites were not run because the modified paths have focused coverage.

Temporary extracted patch regions were used for these final passing checks:

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation residual_quality.py tests/test_residual_quality.py --output-format concise
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation residual_quality.py tests/test_residual_quality.py
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation residual_quality.py tests/test_residual_quality.py --output-format concise
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py" --output-format concise
rustfmt --edition 2024 --check .tmp_patch_validation/interpolate_reference_series_impl.rs .tmp_patch_validation/analysis_dashboard_core.rs .tmp_patch_validation/gl260_rust_ext.rs
```

Scope: nine modified application functions, adjacent forensic/runtime/dashboard
integration blocks, the new diagnostics module and focused tests. An inline Python
AST/`compile()` check also passed on all twelve modified application functions and
both new Python files; required docstrings were verified. Full-file linting was
limited to the required F821 check. Temporary validation artifacts were removed.

Rust toolchain evidence and attempted validation:

```powershell
Get-Command cargo | Select-Object -ExpandProperty Source
cargo --version
Test-Path "$env:USERPROFILE\.cargo\bin\cargo.exe"
cargo check --manifest-path rust_ext/Cargo.toml
```

Cargo resolves to `C:\Users\mmoheban\.cargo\bin\cargo.exe`, version
`cargo 1.93.1 (083ac5135 2025-12-15)`; the executable exists. `cargo check` could not
compile dependency build scripts because the MSVC linker `link.exe` is missing.
The updated Rust source passed extracted-region parser/format checks, but compiled
Rust/Python parity remains unverified. The installed older extension is rejected
for these two changed kernels using `ANALYSIS_REFERENCE_SCHEMA_VERSION`; the
tested Python fallback supplies corrected behavior. Other native kernels remain
available. Compatible builds must match per-channel flags, coverage, values and
summary metrics in the extended runtime parity check.

Suggested commit message: `Corrected residual availability, reference channels and provenance diagnostics`.
