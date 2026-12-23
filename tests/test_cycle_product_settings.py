"""Focused Tk selection persistence and limiting-reagent report checks."""

from types import MethodType, SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest
from test_reaction_endpoint_calibration import app as application_fixture


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """Load isolated production code; return module without writing user settings.

    tmp_path_factory supplies disposable settings storage. Import errors propagate.
    """
    return application_fixture.__wrapped__(tmp_path_factory)


@pytest.fixture(scope="module")
def gui_root(app):
    """Yield one production host/Tk interpreter for the focused widget checks.

    app provides the host class. Creates a local offscreen window and destroys it
    on teardown, avoiding repeated Tcl initialization. Tk errors propagate.
    """
    import tkinter as tk

    root = app.UnifiedApp.__new__(app.UnifiedApp)
    tk.Tk.__init__(root)
    root.geometry("300x100+5000+5000")
    try:
        yield root
    finally:
        root.destroy()


@pytest.mark.parametrize("toolkit", ["ctk", "ttk"])
def test_cycle_temperature_ctk_selection_and_refresh(
    app, monkeypatch, toolkit, gui_root
):
    """Exercise actual CTk dropdown routing, unload/reload and explicit Default.

    app supplies production methods; toolkit selects CTk/ttk. monkeypatch isolates
    persistence and gui_root supplies one Tk interpreter. Returns None; only local
    Tk state changes. Assertions expose lost callbacks/preferences.
    """
    import tkinter as tk

    if toolkit == "ctk" and app.ctk is None:
        pytest.skip("CustomTkinter is not installed")
    if toolkit == "ttk":
        monkeypatch.setattr(app, "ctk", None)
    root = gui_root
    saved = Mock()
    monkeypatch.setattr(app, "_save_settings_to_disk", saved)
    try:
        host = SimpleNamespace(
            df=pd.DataFrame({"T1": [20.0], "T2": [30.0]}),
            cycle_temp_column=tk.StringVar(root, app.CYCLE_TEMP_DEFAULT_LABEL),
            _requested_cycle_temp_column=app.CYCLE_TEMP_DEFAULT_LABEL,
            _prepare_series_globals=Mock(),
            _cycle_ready=lambda: False,
        )
        for name in (
            "_cycle_temp_choices",
            "_refresh_cycle_temp_choices",
            "_on_cycle_temp_selected",
        ):
            setattr(host, name, MethodType(getattr(app.UnifiedApp, name), host))
        combo = app._ui_combobox(
            root,
            textvariable=host.cycle_temp_column,
            values=host._cycle_temp_choices(),
            state="readonly",
        )
        host._cycle_temp_combo = combo
        combo.pack()
        root.update()
        combo.bind("<<ComboboxSelected>>", host._on_cycle_temp_selected)
        if app.ctk is not None:
            combo._dropdown_callback("T2")
        else:
            combo.set("T2")
            combo.event_generate("<<ComboboxSelected>>")
        root.update()
        assert saved.call_count == 1
        assert host._requested_cycle_temp_column == "T2"
        assert app.settings["cycle_temp_column"] == "T2"
        host.df = None
        host._refresh_cycle_temp_choices()
        assert host.cycle_temp_column.get() == "T2"
        host.df = pd.DataFrame({"T1": [20.0]})
        host._refresh_cycle_temp_choices()
        assert combo.get() == "T2"
        host.df["T2"] = [30.0]
        host._refresh_cycle_temp_choices()
        assert combo.get() == "T2"
        # Programmatic profile/marker restoration must supersede stale cache.
        host.cycle_temp_column.set("T1")
        host._refresh_cycle_temp_choices()
        assert host._requested_cycle_temp_column == "T1"
        host.cycle_temp_column.set(app.CYCLE_TEMP_DEFAULT_LABEL)
        host._on_cycle_temp_selected()
        host._refresh_cycle_temp_choices()
        assert combo.get() == app.CYCLE_TEMP_DEFAULT_LABEL
    finally:
        for child in root.winfo_children():
            child.destroy()


def test_final_product_limiting_selector_and_report(app, monkeypatch, gui_root):
    """Build the production card and verify shared designation and report metadata.

    app/monkeypatch provide isolated code/persistence; gui_root owns Tk. Returns None;
    mutates only local Tk/settings state. Invalid template choices clear safely,
    and calculation metadata remains intact. Assertions propagate on regression.
    """
    import tkinter as tk
    from tkinter import ttk

    root = gui_root
    saved = Mock()
    monkeypatch.setattr(app, "_save_settings_to_disk", saved)
    try:
        template = next(
            t
            for t in app._builtin_reaction_templates().values()
            if t.gas_species_id == "hydrogen"
        )
        root._reaction_active_template = lambda: template
        root._reaction_catalog = {}
        root._refresh_reaction_preset_choices = Mock()
        root._attach_tooltip = Mock()
        root._reaction_hub = SimpleNamespace(invalidate=Mock())
        root._reaction_dashboard_last_result = {"old": True}
        for name in (
            "v_product_preset",
            "v_starting_material_display_name",
            "v_starting_material_display_note",
            "v_product_molar_mass",
            "v_starting_mass",
            "v_starting_stoich",
            "v_yield_mode",
            "v_final_product_name",
            "v_final_product_formula",
            "v_final_product_molar_mass",
            "v_product_stoich",
            "_reaction_limiting_reagent_override_var",
            "_reaction_limiting_reagent_display_var",
        ):
            setattr(root, name, tk.StringVar(root, ""))
        root._reaction_limiting_reagent_selector = ttk.Combobox(root)
        frame = ttk.Frame(root)
        root._build_plot_starting_material_section(frame, {"padx": 0, "pady": 0})
        combo = root._plot_limiting_reagent_selector
        choices = root._reaction_limiting_reagent_display_to_id
        selected_id = template.yield_basis.target_reactant_species_id
        label = next(label for label, value in choices.items() if value == selected_id)
        assert combo.cget("values") == root._reaction_limiting_reagent_selector.cget(
            "values"
        )
        combo.set(label)
        combo.event_generate("<<ComboboxSelected>>")
        root.update()
        assert root._reaction_limiting_reagent_override_var.get() == selected_id
        assert (
            app.settings["reaction_limiting_reagent_override_species_id"] == selected_id
        )
        assert saved.call_count == 1
        root._reaction_hub.invalidate.assert_called_once()
        assert root._reaction_dashboard_last_result is None
        result = {
            "core": {"step_results": [{"limiting_species": "Hydrogen"}]},
            "limiting_reagent_override": {"display": label},
        }
        summary = app._reaction_dashboard_visual_summary(template, result)
        assert summary["limiting"] == f"{label} (manual)"
        assert summary["calculated_limiting"] == "Hydrogen"
        assert summary["limiting_source"] == "manual"
        from reaction_hub import ReactionHub

        result["visual_summary"] = summary
        view = SimpleNamespace(
            view_result=lambda: result,
            scope_note=tk.StringVar(root),
            available_metrics=lambda: ["Cumulative uptake"],
            metric_picker=Mock(),
            metric_buttons={},
            metric=tk.StringVar(root, "Cumulative uptake"),
            kpi_vars={
                name: tk.StringVar(root)
                for name in (
                    "Completion estimate",
                    "Total uptake",
                    "Latest cycle uptake",
                    "Product estimate",
                    "Time to completion",
                )
            },
            format_value=ReactionHub.format_value,
            progress={},
            interpretation=tk.StringVar(root),
            status=tk.StringVar(root),
            scope=tk.StringVar(root, "All reactors"),
            _fill_table=Mock(),
            draw_chart=Mock(),
            app=root,
        )
        ReactionHub.change_scope(view)
        assert "Limiting reagent (manual):" in view.interpretation.get()
        assert label in view.interpretation.get()
        assert (
            "Calculated material-balance limiter: Hydrogen" in view.interpretation.get()
        )
        combo.set("Auto (calculated)")
        combo.event_generate("<<ComboboxSelected>>")
        root.update()
        assert app.settings["reaction_limiting_reagent_override_species_id"] == ""
        result.pop("limiting_reagent_override")
        assert (
            app._reaction_dashboard_visual_summary(template, result)["limiting"]
            == "Hydrogen"
        )
        root._reaction_limiting_reagent_override_var.set("not_a_reactant")
        root._refresh_reaction_limiting_reagent_selector(template)
        assert root._reaction_limiting_reagent_override_var.get() == ""
    finally:
        for child in root.winfo_children():
            child.destroy()
