"""Focused checks for shared Auto Title day-offset formatting and editor wiring."""

from types import MethodType, SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.fixture
def title_tokens():
    """Return local day/date tokens for the requested example; no state writes."""
    return {
        "type": "Reaction",
        "day_start": 1,
        "day_end": 1,
        "date_start": "12/22",
        "date_end": "12/23",
    }


def test_day_offset_date_range_and_render(app, title_tokens):
    """Exercise real date-token, title-compute and preview/export title methods.

    app supplies production methods; title_tokens is a private fixture mapping.
    Uses December 22–23 in difference mode and the requested template. Returns
    None; assertions expose changes to dates, arithmetic or shared title routing.
    No Tk windows, settings writes or source mutations occur.
    """
    template = "{type} Day 1-[{day_end}+1] {date_start}-{date_end}"
    owner = SimpleNamespace(
        _base_auto_title_tokens=lambda: dict(title_tokens),
        auto_title_day_mode_var=SimpleNamespace(get=lambda: app.AUTO_TITLE_DAY_DIFF),
        auto_title_template_var=SimpleNamespace(get=lambda: template),
        auto_title_source_var=SimpleNamespace(get=lambda: app.AUTO_TITLE_SOURCE_FULL),
        auto_title_enabled_var=SimpleNamespace(get=lambda: True),
    )
    for name in ("_format_mmdd", "_safe_format_template", "_compute_auto_title_text"):
        setattr(owner, name, MethodType(getattr(app.UnifiedApp, name), owner))
    tokens, warning = app.UnifiedApp._tokens_from_dt_range(
        owner, app.pd.Timestamp("2026-12-22"), app.pd.Timestamp("2026-12-23")
    )
    assert warning is None and tokens["day_end"] == 1
    original = dict(tokens)
    owner._get_auto_title_tokens = lambda _mode: (tokens, None, False)
    expected = "Reaction Day 1-2 12/22-12/23"
    assert owner._compute_auto_title_text() == (expected, None, False, None)
    for preview in (True, False):
        assert (
            app.UnifiedApp._resolve_effective_title(
                owner, "Manual title", preview=preview
            )
            == expected
        )
    assert tokens == original


def test_day_offset_grammar_and_legacy_templates(app, title_tokens):
    """Check whole-day offsets, literal/escaped text and unchanged format syntax.

    Uses production formatter and local tokens, returns None. No mutation or I/O;
    assertions fail if unsupported expressions or token values are reinterpreted.
    """
    cases = {
        "[{day_start}-1]/[{day_end}+0]": "0/1",
        "[ {day_start} - 3 ] / [ {day_end} + 12 ]": "-2 / 13",
        "[{day_end}+1] [{day_end}-1]": "2 0",
        "{type} Day {day_start}-{day_end} {date_start}-{date_end}": (
            "Reaction Day 1-1 12/22-12/23"
        ),
        "{{day_end}} [{{day_end}}+1] {day_end:02d}": "{day_end} [{day_end}+1] 01",
        "[1+2] [{day_end}*2] [{type}+1]": "[1+2] [1*2] [Reaction+1]",
    }
    for template, expected in cases.items():
        assert app.UnifiedApp._safe_format_template(None, template, title_tokens) == (
            True,
            expected,
        )
    injected = {**title_tokens, "type": "[{day_end}+1]"}
    assert app.UnifiedApp._safe_format_template(None, "{type}", injected) == (
        True,
        "[{day_end}+1]",
    )


def test_day_offset_errors_preserve_formatter_contract(app, title_tokens):
    """Return formatting errors safely for missing/noninteger day tokens.

    Fixtures provide the app and copied tokens; returns None without state writes.
    Assertions verify invalid values are not truncated or converted into a title.
    """
    for value in (None, "1", True, 1.5):
        ok, error = app.UnifiedApp._safe_format_template(
            None, "[{day_end}+1]", {**title_tokens, "day_end": value}
        )
        assert not ok and "integer" in error
    for template in ("{unknown}", "[{day_end}+1] {unknown}", "{day_end"):
        ok, error = app.UnifiedApp._safe_format_template(None, template, title_tokens)
        assert not ok and error


def test_title_editor_validates_and_applies_day_offsets(app, monkeypatch):
    """Invoke real Tk Validate/OK callbacks and retain the reusable template.

    app supplies the editor, monkeypatch captures dialogs, and a private Tk root
    owns all widgets. Returns None; updates only local variables, destroys widgets
    even on failure, and propagates Tk errors. No profiles/settings are written.
    """
    import tkinter as tk
    from tkinter import ttk

    notices, warnings, previews = [], [], []
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *args: notices.append(args))
    monkeypatch.setattr(
        app.messagebox, "showwarning", lambda *args: warnings.append(args)
    )
    root = tk.Tk()
    root.withdraw()
    try:
        template = "{type} Day 1-[{day_end}+1] {date_start}-{date_end}"
        root.auto_title_template_var = tk.StringVar(root, template)
        root._safe_format_template = MethodType(
            app.UnifiedApp._safe_format_template, root
        )
        root._update_auto_title_preview = lambda: previews.append(
            root.auto_title_template_var.get()
        )
        app.UnifiedApp._open_auto_title_template_editor(root)
        window = root._auto_title_template_window
        assert any(
            isinstance(w, ttk.Label) and "[{day_end}+1]" in w.cget("text")
            for w in window.winfo_children()
        )
        buttons = {
            w.cget("text"): w
            for frame in window.winfo_children()
            for w in frame.winfo_children()
            if isinstance(w, ttk.Button)
        }
        buttons["Validate"].invoke()
        assert notices and "Reaction Day 1-7 1/13-1/19" in notices[-1][1]
        buttons["OK"].invoke()
        assert previews == [template] and not warnings
        assert root.auto_title_template_var.get() == template
        assert root._auto_title_template_window is None
    finally:
        root.destroy()
