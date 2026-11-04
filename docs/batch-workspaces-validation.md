# Batch workspace validation

Implemented November 4, 2026. This change concerns Python UI and workspace persistence; calculation algorithms and Rust routing are unchanged. No version or git actions were performed.

## Scope

The patched blocks cover batch normalization, collection/restoration of chemistry inputs, batch controls and transitions, profile document building and atomic writing, workspace serialization/deserialization/restoration, autosave, setting-variable binding registration, Analysis result persistence, and batch-aware Compare loading/marker saving. Only the added callback block was extracted from the large Data-tab builder. All extracted methods were checked for docstrings and compiled independently. Existing source encoding and CRLF line endings were preserved.

## Commands and results

Commands ran from the repository root using `.\.venv-314t\Scripts\python.exe`. Temporary extracted blocks were stored in `.tmp_patch_validation` and deleted after checks.

- Patched-block syntax and function docstrings: AST parse/compile and docstring assertions over extracted blocks and `tests/test_profile_batches.py` passed.
- `python -m ruff check --target-version py312 --ignore F821 .tmp_patch_validation tests/test_profile_batches.py`: passed. Undefined names are intentionally excluded for extracted methods, whose imports and class context remain in the main application.
- `python -m ruff format --target-version py312 --check .tmp_patch_validation tests/test_profile_batches.py`: passed. Formatted snippets were also verified against production source.
- `python -m ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation tests/test_profile_batches.py`: passed.
- `python -m ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`: passed. This is the required whole-file undefined-name exception to scoped linting.
- `python -m pytest -q --tb=short tests/test_profile_batches.py`: the first eight checks passed, covering persistence round trips, clean creation, history retention, failed restore/busy guards, atomic-write failure, inactive-batch comparison loading, inactive-batch marker saving, and chemistry-input restoration.
- `python -m pytest -q --tb=line tests/test_profile_batches.py -k "existing or real_tk"`: passed: 2 checks, 8 deselected, in 9.58 seconds. Together with the eight completed behavioral checks, all ten focused checks passed across targeted runs.

## Limits and investigation notes

The focused checks isolate profile files and application settings from user data. Workbook decoding and full application restoration are exercised through the existing canonical paths in production; an interactive end-to-end session against the user's workbooks has not been performed. Switching can still require workbook loading and column application. Source workbooks remain external references rather than embedded copies.

An additional pre-existing built-in dashboard regression was attempted unchanged. Its lightweight harness lacks `_get_column_trace_legend_labels`, which the serializer already required before this change. This unrelated harness defect was left unchanged; the existing Analysis profile persistence regression remains included. Slow pytest failure reporting was traced to reparsing the large application module, and subsequent focused checks used shorter tracebacks.

No Cargo commands were required: this change adds no compute path and does not modify the Rust core or backend fallback policy.
