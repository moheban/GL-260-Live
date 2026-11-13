# Quiet startup for locked axis ranges

Profile restore called the same interactive range-refresh method used by the
Refresh Axis Ranges buttons. It therefore displayed an informational dialog when
all saved auto-range flags were disabled. `_refresh_axis_ranges` now accepts
`notify_locked=True`; `_finalize_profile_restore` passes False. The early return
still preserves locked ranges and avoids range computation. Interactive refresh,
enabled-axis updates, settings saves and missing-data error handling retain their
existing behavior.

Four direct checks executed the extracted real methods: quiet profile restore,
explicit locked-axis notification, enabled time-range updates/save, and unchanged
missing-data handling. All passed. Modified methods were syntax-compiled and
checked for docstrings. Exact static commands (all passed):

- `ruff check --target-version py312 --ignore F821 .tmp_patch_validation`
- `ruff format --target-version py312 --check .tmp_patch_validation`
- `ruff check --target-version py312 --select E9,F401,F811 .tmp_patch_validation`
- `ruff check --target-version py312 --select F821 "GL-260 Data Analysis and Plotter.py"`

Only `_finalize_profile_restore` and `_refresh_axis_ranges` were extracted and
formatted. Temporary patch-validation artifacts were removed before handoff.
UI-only Rust exemption applies. No version or Git actions; live full startup was
not exercised.
