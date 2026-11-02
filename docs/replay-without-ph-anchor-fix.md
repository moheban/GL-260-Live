# Analysis without a pH anchor

Date: 2026-11-02

## Cause and correction

Import from Cycle Analysis, Run Analysis, and Replay Plan on Real Cycles all
dispatch the same cycle simulation and Analysis dashboard builder. Without a
measured pH anchor, calibration correctly returns `None`. The dashboard's target
requirement selection then called `correction_payload.get(...)` unconditionally,
raising `AttributeError`. The base speciation job could finish independently and
render an empty timeline, hiding the cycle worker's status message. Replay never
reached its completion callback or optional measured-uptake prompt.

The dashboard now checks whether calibration is available before selecting the
calibrated target. An explicit null calibration in a worker snapshot also takes
precedence over a previous run's cached correction. Uncalibrated runs retain
their calculated pH and normal requirement selection. Analysis worker failures
now produce a dialog and a debug-log entry even when the caller uses
`notify=False`.

This fixes Python state handling and error reporting, not numerical algorithms.
The Rust kernels and Python numerical fallback are unchanged. No application or
crate version was changed, and no git actions were performed.

## Validation

- Reproduced the exact `NoneType` exception using the saved four-cycle Analysis
  snapshot without changing the user's workbook or settings.
- After the fix, the real cycle worker and runtime builder each returned all four
  rows from that snapshot without a pH anchor.
- Focused tests exercise the real cycle worker with native routing and forced
  Python fallback, with absent and stale calibration, successful render completion,
  the uptake-prompt callback, and an injected failure that must display a dialog.
- Existing replay mass calibration and anchor-continuation tests are included.
- Result: **19 tests passed**. Patched-block syntax, lint, formatting, import
  hygiene, docstrings and full-entry-file undefined-variable checks all passed.

Commands:

```powershell
.\.venv-314t\Scripts\python.exe -X utf8 -m pytest tests/test_analysis_without_anchor.py tests/test_replay_mass_continuation.py -q --tb=short
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E4,E7,E9,F --ignore F821 .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"
```

Static checks cover extracted changed dashboard branches, the cycle error callback,
and the new focused tests. Syntax and docstrings are checked for modified methods
and new test functions. Temporary probe and validation files are deleted at handoff.
Broader suites and a live GUI interaction are outside this targeted validation.

Restart the application to load the corrected Python code. A native rebuild is
not required. Import the real cycles and run Analysis or Replay normally; a pH
anchor is optional, and Replay asks about measured net uptake after success.
