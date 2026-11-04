"""Check replay-derived values, VDW adoption and real-Tk presentation."""

from types import SimpleNamespace

import pytest
from test_analysis_without_anchor import Value
from test_replay_mass_continuation import real_cycles

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_accepted_mass_updates_headspace_and_summary(app, monkeypatch):
    """Accept measured mass through the production prompt and verify both volumes.

    Uses isolated settings, numeric controls and real calibrated cycle inventory.
    Returns None; checks that gas headspace, total vessel volume and tile values
    share the same accepted calibration, with only one Analysis dispatch.
    """
    monkeypatch.setattr(app, "settings", {})
    monkeypatch.setattr(app, "volume", 9.0, raising=False)
    payload = real_cycles(app)
    mass = (
        sum(row["selected_moles"] for row in payload["cycle_transfer"]) * app.SOL_MW_CO2
    )
    headline, details = Value(), Value()
    runs, saves = [], []
    harness = SimpleNamespace(
        v_volume=Value(9.0),
        _input_reaction_headspace_var=headline,
        _input_reaction_calculated_var=details,
        _sol_cycle_payloads={"Analysis": payload},
        _sol_cycle_results_map={},
        _get_cycle_payload_for_workflow=lambda key: payload,
        _analysis_cycle_signature_from_payload=lambda value: "real-cycles",
        _collect_solubility_form_data=lambda: {"reaction_solution_volume": 2.51},
        _solubility_vars={"analysis_total_vessel_volume_l": Value("11.51")},
        _schedule_save_settings=lambda: saves.append(True),
        _run_analysis_scenario=lambda **kwargs: runs.append(kwargs),
    )

    def apply_payload(**kwargs):
        """Install calibrated payload and invoke the production read-only refresh."""
        harness._sol_cycle_payloads["Analysis"] = kwargs["payload"]
        app.UnifiedApp._refresh_input_reaction_calculated_values(harness)

    harness._apply_cycle_payload_to_solubility = apply_payload
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *args, **kwargs: True)
    monkeypatch.setattr(app.simpledialog, "askfloat", lambda *args, **kwargs: mass)
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *args, **kwargs: None)
    app.UnifiedApp._prompt_replay_consumed_mass(harness)
    assert harness.v_volume.get() == pytest.approx(1.49)
    assert app.settings["vessel_volume"] == pytest.approx(1.49)
    assert app.volume == pytest.approx(1.49)
    assert float(
        harness._solubility_vars["analysis_total_vessel_volume_l"].get()
    ) == pytest.approx(4.0)
    assert "1.49 L" in headline.get()
    assert "4 L" in details.get()
    assert "mol" in details.get() and "g/cycle" in details.get()
    assert len(runs) == len(saves) == 1


def test_invalid_headspace_never_changes_gas_settings(app, monkeypatch):
    """Reject invalid inferred liters before mutating any UI, settings or runtime."""
    monkeypatch.setattr(app, "settings", {"vessel_volume": 3.0})
    monkeypatch.setattr(app, "volume", 3.0, raising=False)
    harness = SimpleNamespace(v_volume=Value(3.0))
    for invalid in (0, -1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            app.UnifiedApp._adopt_replay_headspace_volume(harness, invalid)
    assert harness.v_volume.get() == app.settings["vessel_volume"] == app.volume == 3.0


def test_summary_restores_and_clears_without_changing_inputs(app, monkeypatch):
    """Display saved calibration metadata then clear it across a batch boundary.

    Uses read-only variable stubs and a persisted-result-shaped mapping. Returns
    None; asserts rendering never overwrites manually edited gas volume.
    """
    monkeypatch.setattr(app, "settings", {"vessel_volume": 7.0})
    calibration = dict(
        headspace_volume_l=1.49,
        liquid_volume_l=2.51,
        total_vessel_volume_l=4,
        measured_mass_g=500,
        consumed_co2_moles=11.36,
        cycle_count=4,
    )
    harness = SimpleNamespace(
        _input_reaction_headspace_var=Value(),
        _input_reaction_calculated_var=Value(),
        _sol_cycle_payloads={},
        _sol_cycle_results_map={"Analysis": {"replay_mass_calibration": calibration}},
        v_volume=Value(7.0),
    )
    app.UnifiedApp._refresh_input_reaction_calculated_values(harness)
    assert "1.49 L" in harness._input_reaction_headspace_var.get()
    assert "125 g/cycle" in harness._input_reaction_calculated_var.get()
    assert app.settings["vessel_volume"] == harness.v_volume.get() == 7.0
    harness._sol_cycle_payloads["Analysis"] = {"cycle_transfer": [{"cycle_id": 1}]}
    app.UnifiedApp._refresh_input_reaction_calculated_values(harness)
    assert "not available" in harness._input_reaction_headspace_var.get()
    harness._sol_cycle_results_map.clear()
    app.UnifiedApp._refresh_input_reaction_calculated_values(harness)
    assert "not available" in harness._input_reaction_headspace_var.get()
    assert "125" not in harness._input_reaction_calculated_var.get()


def test_real_tk_tile_is_below_target_controls(app):
    """Construct the production tile on a withdrawn root and verify its placement.

    Uses real Tk variables/labels and destroys the window in all cases. Returns
    None; widget construction and layout failures propagate to pytest.
    """
    root = app.tk.Tk()
    root.withdraw()
    try:
        root._sol_cycle_payloads = {}
        root._sol_cycle_results_map = {}
        root._refresh_input_reaction_calculated_values = (
            app.UnifiedApp._refresh_input_reaction_calculated_values.__get__(root)
        )
        stack = app.ttk.Frame(root)
        stack.pack()
        target = app.ttk.LabelFrame(stack, text="Target pH Controls")
        target.grid(row=0, column=0)
        app.UnifiedApp._build_input_reaction_calculated_values(root, stack)
        card = next(child for child in stack.winfo_children() if child is not target)
        assert card.cget("text") == "Calculated Values for input reaction."
        assert int(card.grid_info()["row"]) == 1
        assert "not available" in root._input_reaction_headspace_var.get()
    finally:
        root.destroy()
