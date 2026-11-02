# Startup and worksheet loading regression — 2026-11-02

The in-app Rust rebuild used `maturin develop` without `--release`. The installed extension matched the unoptimized debug DLL produced at 11:27 exactly (SHA-256 `4E924B8623980243F75B80A9A6FCE8276606902376D7BFC34E9C1D8B109B8BF9`). This replaced the earlier optimized extension and affected every accelerated path, including worksheet loading and column preparation.

A diagnostic stack captured during startup showed the worker inside `read_excel_sheet_core`, called by `_build_stitched_dataframe_in_worker`. Tk was servicing its main loop. A later stack showed the worker idle; the user reported startup eventually completed after eight minutes. The initial three-minute UI stall was not sampled while active, so its exact call stack remains unverified. The last existing log line alone does not prove an event-loop deadlock.

## Changes

- In-app rebuilds, installer default/GNU builds, installer remediation commands, and the backend validator now request release optimization.
- The startup readiness poll uses the autosave apply message while the autosave completion timer owns pending work, preventing the two timers from alternating labels.
- The shared worksheet router prints start, backend, completion time, row count, fallback reason, and final Python read failures to the launching terminal.
- Installed the rebuilt optimized extension. Installed SHA-256 matches the release DLL: `73668DE5BD0455B351893A4743C0CE0ABB7AAEFB79CD90C583B288D9D7097900`.
- Numerical kernels and Python fallback semantics are unchanged. No version or Git changes were made.

## Measurements and checks

Actual workbook: 81.5 MB; selected worksheet: Batch 4 Day 0–3; returned frame: 249,656 rows × 16 columns.

| Path | Elapsed |
| --- | ---: |
| Installed debug native kernel, GIL disabled | 166.49 s |
| Installed debug native kernel, GIL enabled | 206.72 s |
| Release native reader including Python conversion, GIL disabled | 15.27 s |
| Python/openpyxl reference | 97.91 s |

The two debug runs overlapped in time; timings are diagnostic observations rather than controlled benchmark averages. Release still included more work than the debug kernel-only measurement. Full `pandas.testing.assert_frame_equal` passed for the real worksheet, including dtypes. End-to-end GUI startup and column-apply wall time must be checked after restarting the running application, which retains the old DLL.

28 Excel/CSV tests passed against the exact release DLL subsequently installed. Six focused tests passed for build arguments, installer/validator release flags, and pending autosave splash text. Four existing checks also passed: multi-sheet stitched-series parity, single-owner autosave completion, splash gating until restore completion, and GNU build tool routing (38 checks total).

Cargo preflight checked `Get-Command cargo -All`, the actual `%USERPROFILE%/.cargo/bin/cargo.exe`, and `cargo --version`: the selected executable was `C:/Users/mmoheban/.cargo/bin/cargo.exe`, reporting Cargo 1.93.1. A second PATH entry under Python Scripts was not used. Release compilation succeeded with ten existing Rust unused-variable/assignment warnings; no Rust source was modified.

## Validation commands

Commands below were run from the repository root. The build used `RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu`, `PYO3_PYTHON` pointing to the resolved virtual-environment interpreter, `CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=C:/Users/mmoheban/mingw64/bin/gcc.exe`, and `CARGO_TARGET_DIR=%LOCALAPPDATA%/GL-260/cargo-target/stable_x86_64_pc_windows_gnu/x86_64_pc_windows_gnu`. Cargo and MinGW bin directories were prepended to PATH.

- `.\.venv-314t\Scripts\python.exe -m maturin build --release --manifest-path rust_ext/Cargo.toml --target x86_64-pc-windows-gnu --interpreter .venv-314t/Scripts/python.exe` — passed.
- `.\.venv-314t\Scripts\python.exe -m pip install --force-reinstall --no-deps "$env:LOCALAPPDATA/GL-260/cargo-target/stable_x86_64_pc_windows_gnu/x86_64_pc_windows_gnu/wheels/gl260_rust_ext-0.1.0-cp314-cp314t-win_amd64.whl"` — passed.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q tests/test_excel_native_reader.py tests/test_csv_native_io.py` — 28 passed, with `GL260_TEST_RUST_PATH` set to the release DLL in the target directory.
- `.\.venv-314t\Scripts\python.exe -X gil=1 -m pytest -q tests/test_startup_release_restore.py` — six passed.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_startup_release_restore.py` — passed after correcting long lines.
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_startup_release_restore.py` — passed after formatting extracted regions.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_startup_release_restore.py` — passed.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"` — passed.

Static scope: `_run_maturin_develop_build`, `_read_excel_dataframe`, the changed message block in `_poll_startup_loading_completion`, installer `_ensure_rust_backend`, validator `main`, and the new test file. Extracted blocks were parsed/compiled and function docstrings checked using Python stdin scripts (`python.exe -X gil=1 -`). The application-wide F821 check was the only full-application lint pass. Temporary lint/diagnostic artifacts were removed at handoff. Broader numerical suites were not expanded because the change selects optimization for unchanged kernels; targeted reader parity, routing and startup/build checks cover the affected behavior.

The optional `py-spy` diagnostic package was temporarily installed in the virtual environment, but could not recognize this free-threaded Python process; it was uninstalled after investigation. Stack evidence instead came from Python 3.14's diagnostic remote execution API; the probe only wrote local stack/state diagnostics and did not alter application data or control flow.
