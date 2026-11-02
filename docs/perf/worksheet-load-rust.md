# Native worksheet loading (2026-11-02)

The earlier CSV work accelerated importing into a workbook. Loading the imported
worksheet still called `pandas.read_excel(..., engine="openpyxl")` through
`_read_excel_dataframe`. Single-sheet loading, multi-sheet stitching and other
shared-reader callers paid this cell-by-cell Python decoding cost.

## Measurement and implementation

The current saved workbook's **Batch 4 Day 0-3** sheet has **249,656 rows and 16
columns**. Two direct Python reads took **84.633 s** and **58.067 s**. The final
native path took **7.519 s**, including compatibility scanning, date conversion
and pandas DataFrame construction. These are isolated worksheet-read timings;
application startup, stitching, plotting and UI refresh are not included. Results
vary with filesystem caching and machine load.

`read_excel_sheet_core` in `rust_ext/src/excel_io.rs`, registered by
`rust_ext/src/lib.rs`, uses the Rust calamine reader. ZIP/XML decoding runs detached
from Python execution and returns cell values without constructing openpyxl Cell
objects. Python retains openpyxl's exact serial-date conversion and the same
pandas TextParser inference used by the previous Excel adapter. This preserves
date epochs, millisecond rounding, column names, NA tokens and inferred dtypes.

The shared `_read_excel_dataframe` helper now routes supported named-sheet reads
through `gl260_excel_io.py`. It retains the existing pandas/openpyxl call for
Python-only mode, unavailable/older/unhealthy native backends, unsupported workbook
constructs and failed native calls. Reads create fresh data rather than caching
frames, so file changes and Rescan continue to load current values.

Calamine and openpyxl differ on some authored text. A streaming Rust compatibility
pass rejects rich text, Excel `_x` escape constructs and significant boundary
whitespace without `xml:space="preserve"`. Those cases use Python without marking
a healthy native kernel unhealthy. This check covers the selected worksheet and
the workbook's shared-string table. The additional scan accounts for the increase
from the first 4.790 s prototype to the final 7.519 s measurement.

The actual large worksheet passed a full `assert_frame_equal` comparison, including
dtypes, with `rtol=1e-12` and `atol=1e-12`. The source workbook was only read.

## Validation and commands

The focused run passed **28 tests**: 13 reader cases plus the 15 existing native
CSV import/transaction cases. Reader checks cover 1900/1904 dates, ISO dates,
durations/time values, the 1900 leap-year edge, blank and offset layouts,
duplicate/missing headers, formulas' cached results, shared strings, rich-text
fallback, numeric/NA/error/boolean inference, Python-only/failure routing and
fresh reads after workbook changes. Broader unrelated application tests were not
run because the implementation changes the shared file reader and native exports.

Commands were run from the repository root:

- `Get-Command cargo -All`, `cargo --version`,
  `Test-Path "$env:USERPROFILE/.cargo/bin/cargo.exe"`, and
  `& "$env:USERPROFILE/.cargo/bin/cargo.exe" +stable-x86_64-pc-windows-gnu --version`:
  usable rustup Cargo 1.93.1 confirmed, ahead of the Python Scripts shim. The user's
  `mingw64/bin/gcc.exe` also exists.
- `cargo +stable-x86_64-pc-windows-gnu build --release --manifest-path rust_ext/Cargo.toml --target x86_64-pc-windows-gnu`:
  passed with ten pre-existing warnings in unrelated numerical code.
- `.\.venv-314t\Scripts\python.exe -X utf8 -m pytest tests/test_excel_native_reader.py tests/test_csv_native_io.py -q --tb=short`:
  28 passed. Built-DLL testing set `GL260_TEST_RUST_PATH` to
  `%LOCALAPPDATA%/gl260-csv-rust-target/x86_64-pc-windows-gnu/release/gl260_rust_ext.dll`.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E4,E7,E9,F --ignore F821 .tmp_patch_validation`.
- `.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_patch_validation`.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`.
- `.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`.
- `& "$env:USERPROFILE/.cargo/bin/rustfmt.exe" --edition 2024 --check rust_ext/src/excel_io.rs`.

Scoped Python checks passed on copies of the new module and test code, plus only
the modified `_read_excel_dataframe` function from the entry file. Syntax was
checked with `compile` and every new/modified Python function's docstring was
checked through AST. The entry file retains its UTF-8 BOM and CRLF line endings.
Temporary patch-validation snippets are removed before handoff.

Build environment: `PYO3_PYTHON` points at `.venv-314t/Scripts/python.exe`,
`CARGO_TARGET_DIR=%LOCALAPPDATA%/gl260-csv-rust-target`, and the user's
`mingw64/bin` and `.cargo/bin` are prepended to PATH. Packaging additionally sets
`RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu` and uses:

- `.\.venv-314t\Scripts\python.exe -X utf8 -m maturin build --release --manifest-path rust_ext/Cargo.toml --target x86_64-pc-windows-gnu --interpreter .\.venv-314t\Scripts\python.exe --out "$env:LOCALAPPDATA\gl260-csv-rust-target\wheels"`.
- `.\.venv-314t\Scripts\python.exe -X utf8 -m pip install --force-reinstall --no-deps "$env:LOCALAPPDATA\gl260-csv-rust-target\wheels\gl260_rust_ext-0.1.0-cp314-cp314t-win_amd64.whl"`:
  successfully installed the release wheel into `.venv-314t`.
- `.\.venv-314t\Scripts\python.exe -X utf8 -m pytest tests/test_excel_native_reader.py -q --tb=short`:
  **13 passed in 1.64 s** against the installed extension without a DLL override.
  A separate fresh-process import confirmed `read_excel_sheet_core` is exported
  from the installed package. Restart the application to load the new extension.

The read benchmark and parity comparison ran as inline stdin harnesses with
`.\.venv-314t\Scripts\python.exe -X utf8 -`. No application/crate version changes
or git operations were performed.

Reader API references: [calamine XLSX reader](https://docs.rs/calamine/latest/calamine/struct.Xlsx.html)
and [typed cell values](https://docs.rs/calamine/latest/calamine/enum.Data.html).
