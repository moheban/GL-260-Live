# Custom temperature palette validation

Implemented December 24, 2026 (BUG FIX MODE label). UI-only change; no version, git, or Rust changes.

## Scope and results

- Added `temperature_palettes.py` and replaced the two temperature selector blocks in the main application. Extended both selection-acceptance conditions and normalization to register custom palettes and fall back when a custom definition is missing or invalid.
- Focused inline Python checks passed for blue/red endpoints, Agg rendering, JSON persistence round trip, malformed-library handling and production normalization fallback. Real Tk checks passed for reverse/add/remove/save, cancel without mutation, and declining replacement. Existing atomic settings persistence writes the complete settings mapping, including the new library.
- Timing: 1,000 unchanged library registrations took 0.0066 seconds locally. Compiled gradients use an LRU cache capped at 128; unchanged registry entries are not rebuilt.
- Syntax checked with `ast.parse` for extracted modified main blocks and the complete new module. Snippet wrappers retained original indentation to avoid formatter artifacts.
- Required lint checks passed with the commands below. Main snippets covered the new import, registration/fallback block, both selector expressions and both selection-acceptance blocks. F821 was excluded from isolated snippets and checked on the entire main file.

## Commands

Commands used `.\.venv-314t\Scripts\python.exe -m` as the module runner. `PATCH` denotes the extracted snippet at `C:\Users\mmoheban\AppData\Local\Temp\gl260_patch_qkfwpmqb\patched.py`.

- `ruff check --target-version py312 --ignore F821 PATCH`
- `ruff format --target-version py312 --check PATCH`
- `ruff check --target-version py312 --select E9,F401,F811 PATCH`
- `ruff check --target-version py312 temperature_palettes.py`
- `ruff format --target-version py312 --check temperature_palettes.py`
- `ruff check --target-version py312 --select E9,F401,F811 temperature_palettes.py`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py`
- `.\.venv-314t\Scripts\python.exe scripts/build_user_manual.py --check`

All passed. Temporary snippet directories were managed by `TemporaryDirectory` and removed on success and failure. Initial scoped formatting findings were corrected before the final passing run.

## Limits

The full application was not launched against a production workbook. Tk behavior was exercised directly against the production editor and selector. Plotting was checked with Agg; physical printing and full application restart were not exercised. No broad regression suite was run because the change is restricted to palette UI/settings and Matplotlib registration.

Suggested commit message: Added custom temperature color schemes with a live editor.
