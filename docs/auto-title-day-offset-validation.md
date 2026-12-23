# Auto Title day-offset validation

Implemented December 23, 2026. The shared `_safe_format_template` formatter now
recognizes `[{day_start}+N]`, `[{day_start}-N]`, `[{day_end}+N]`, and
`[{day_end}-N]`, where N is a nonnegative integer. Optional whitespace is allowed.
It resolves these expressions before ordinary placeholder substitution, using
the original integer token values without changing dates, settings, or datasets.
Zero and negative results are displayed without clamping. Other bracketed text,
escaped braces, and existing Python format specifications retain their behavior.
There is no general expression evaluator or recursive evaluation of token text.

The template editor lists offset examples. Validate, OK, preview, and render/export
title resolution already share this formatter, so no parallel title path was added.
When the selected day-count mode produces `day_end=1` for December 22–23,
`{type} Day 1-[{day_end}+1] {date_start}-{date_end}` produces exactly
`Reaction Day 1-2 12/22-12/23`. Date placeholders and day-count modes are unchanged.
Formatting failures retain the existing error-return/manual-title fallback contract.

This is UI-only title formatting; Rust core expansion/build and numeric backend
parity checks do not apply. The required Python performance skill informed the
implementation: a single restricted-pattern pass over short title text, with no
dataset copies or additional date-range computation. No version or Git changes
were performed.

## Focused behavior

Command run from the repository root:

```powershell
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 -m pytest -q tests/test_auto_title_offsets.py --disable-warnings --maxfail=1 --tb=short
```

Result: **4 passed**. Tests use production methods through the isolated application
fixture and a private Tk root. They cover the exact requested date-range example,
normal and preview render-title resolution, addition/subtraction/whitespace,
multiple offsets, zero/negative results, legacy placeholders/format specs, escaped
braces, literal unsupported bracket text, nonrecursive token text, malformed or
missing fields, noninteger-day rejection, and actual editor Validate/OK callbacks.
No live workbook or user profile was modified. No broad unrelated suite was run.

## Scoped static checks and manual build

Temporary `.tmp_title_offset_validation` extracts contained the modified formatter,
changed editor guidance/docstring, and the new test file. Python `compile(...)`
checked extracted syntax; AST inspection verified modified and nested function
docstrings. No full-file syntax compilation or general lint was run. Full-main
F821 was the required exception to patched-block lint scope.

```powershell
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --ignore F821 .tmp_title_offset_validation
.\.venv-314t\Scripts\python.exe -m ruff format --target-version py312 --check .tmp_title_offset_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select E9,F401,F811 .tmp_title_offset_validation
.\.venv-314t\Scripts\python.exe -m ruff check --target-version py312 --select F821 'GL-260 Data Analysis and Plotter.py'
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py
.\.venv-314t\Scripts\python.exe -X gil=1 -X utf8 scripts/build_user_manual.py --check
```

Final checks passed. An initial docstring extract used a one-line `repr`, producing
an artificial long-line/format failure; it was replaced with the actual multiline
source docstring. Formatter and test formatting was applied only within patched
regions. Temporary validation artifacts were removed and their absence verified.

Suggested commit message: **Added integer day offsets to Auto Title templates.**
