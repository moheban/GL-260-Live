"""Focused production-path checks for fresh runs and measured Planning progress."""

from types import SimpleNamespace

import pytest
from test_planning_partial_endpoint import setup_plan

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_shared_endpoint_and_batch_titles(app, monkeypatch):
    """Use real Tcl bindings to prove target aliases share edits and titles expand.

    Accepts isolated module/patch fixtures; returns None. Uses no windows or user
    settings. Tcl and assertion failures propagate for actionable diagnostics.
    """
    monkeypatch.setattr(
        app,
        "settings",
        {"solubility_inputs": {}, "profile_identifiers": {"batch_number": "Run B"}},
    )
    root = app.tk.Tcl()
    monkeypatch.setattr(app.tk, "_default_root", root)
    harness = SimpleNamespace(_schedule_save_settings=lambda: None)
    harness._bind_setting_var = app.UnifiedApp._bind_setting_var.__get__(harness)
    create = app.UnifiedApp._create_persistent_solubility_var.__get__(harness)
    variables = [
        create(key)
        for key in (
            "forced_ph_target",
            "reaction_target_ph",
            "diag_target_ph",
            "planning_stop_ph",
            "carbonate_target_ph",
        )
    ]
    assert all(var is variables[0] for var in variables)
    variables[2].set("11.45")
    assert all(var.get() == "11.45" for var in variables)
    assert app.settings["solubility_inputs"]["forced_ph_target"] == "11.45"
    assert app._resolve_batch_title("{Batch}: {other}") == "Run B: {other}"
    assert "Run B" in app._render_plot_title_scientific_indices("{Batch} COâ‚‚")


def test_fresh_run_uses_registered_defaults(app):
    """Prove defaults discard measured inputs while preserving typed bool values.

    Takes isolated module fixture and returns None without persistence or UI.
    Assertions expose inherited observations or invalid boolean default types.
    """
    harness = SimpleNamespace(
        _batch_input_bindings=[
            (None, ("solubility_inputs", "water_mass_g"), "", str),
            (None, ("solubility_inputs", "carbonate_mode_enabled"), False, bool),
        ],
        _solubility_vars={"water_mass_g": None, "analysis_measured_ph": None},
        _solubility_default_values={},
    )
    state = app.UnifiedApp._fresh_run_analysis_state(harness)
    assert state["solubility_inputs"]["water_mass_g"] == ""
    assert state["solubility_inputs"]["analysis_measured_ph"] == ""
    assert state["solubility_inputs"]["carbonate_mode_enabled"] is False
    assert "sol_workflow_comparison_state" not in state


def test_real_cycles_keep_measured_pressure_and_dose(app, monkeypatch):
    """Verify measured cycles survive endpoint planning with native/fallback parity.

    Uses real Planning generation and two nonzero-trough measurements. Returns
    None; local settings/model health can change in the isolated app fixture.
    Checks each historical inventory and the revised target endpoint.
    """
    harness, form, params = setup_plan(app)
    form["planning_charge_pressures_psig"] = [700, 680, 650, 630, 600, 580, 560, 540]
    form["planning_completed_cycles"] = [
        dict(
            cycle_id=1,
            peak_pressure_psi=711.5,
            trough_pressure_psi=31.5,
            mean_temperature_c=30,
        ),
        dict(
            cycle_id=2,
            peak_pressure_psi=679.4,
            trough_pressure_psi=29.4,
            mean_temperature_c=32,
        ),
    ]
    first = harness._generate_planning_cycle_payload(
        form.copy(), SimpleNamespace(params=params)
    )
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    second = harness._generate_planning_cycle_payload(
        form.copy(), SimpleNamespace(params=params)
    )
    for payload in (first, second):
        for actual, expected in zip(
            payload["cycle_transfer"][:2],
            form["planning_completed_cycles"],
            strict=True,
        ):
            assert actual["completed"] is True
            assert actual["peak_pressure_psi"] == expected["peak_pressure_psi"]
            assert actual["trough_pressure_psi"] == pytest.approx(
                expected["trough_pressure_psi"]
            )
            assert actual["mean_temperature_c"] == expected["mean_temperature_c"]
        assert payload["cycle_transfer"][-1]["ph_after"] == pytest.approx(
            form["carbonate_target_ph"], abs=1e-5
        )
    assert first["total_moles_vdw"] == pytest.approx(
        second["total_moles_vdw"], rel=1e-6
    )


def test_live_update_preserves_future_slots(app):
    """Verify debounced updates replace measured peaks and freeze remaining inputs.

    Uses callback/variable substitutes and returns None; no worker or files are
    created. Assertions cover epoch invalidation and future pressure retention.
    """
    callbacks, jobs = [], []
    value = ["730, 720, 710, 700, 690, 680"]
    variable = SimpleNamespace(
        get=lambda: value[0], set=lambda text: value.__setitem__(0, text)
    )
    h = SimpleNamespace(
        _live_planning_form={"planning_headspace_pressure_high_psi": 730},
        _live_planning_solver_inputs=object(),
        _planning_charge_pressures_var=variable,
        after=lambda delay, callback: callbacks.append(callback) or "pending",
        _schedule_planning_projection=lambda form, solver: jobs.append(form),
    )
    payload = dict(
        cycle_payload_origin="real_identified_cycle_analysis",
        cycle_transfer=[
            dict(peak_pressure_psi=705, trough_pressure_psi=20),
            dict(peak_pressure_psi=675, trough_pressure_psi=25),
        ],
    )
    app.UnifiedApp._queue_live_planning_update(h, payload)
    callbacks[0]()
    assert app._parse_planning_charge_pressures(value[0]) == [
        705,
        675,
        710,
        700,
        690,
        680,
    ]
    assert jobs[0]["planning_charge_pressures_psig"][:6] == [
        705,
        675,
        710,
        700,
        690,
        680,
    ]
    assert jobs[0]["planning_cycle_co2_g"] is None


def test_run_restore_clears_observations_and_reference_learning(app, monkeypatch):
    """Restore fresh defaults through production bindings without stale learning.

    Takes isolated fixtures and returns None; mutates only temporary settings and
    Tcl variables. Checks that references and endpoint aliases remain run scoped.
    """
    monkeypatch.setattr(
        app,
        "settings",
        {
            "solubility_inputs": {},
            "verified_ph_reference_runs": [{"old": True}],
            "measured_ph_response_calibration": {"old": True},
        },
    )
    root = app.tk.Tcl()
    monkeypatch.setattr(app.tk, "_default_root", root)
    h = SimpleNamespace(
        _schedule_save_settings=lambda: None,
        _settings_dict=lambda: app.settings,
        _solubility_vars={},
    )
    h._bind_setting_var = app.UnifiedApp._bind_setting_var.__get__(h)
    create = app.UnifiedApp._create_persistent_solubility_var.__get__(h)
    for key in ("reaction_target_ph", "forced_ph_target", "carbonate_target_ph"):
        h._solubility_vars[key] = create(key)
    h._solubility_vars["reaction_target_ph"].set("11.45")
    fresh = app.UnifiedApp._fresh_run_analysis_state(h)
    app.UnifiedApp._batch_apply_analysis_state(h, fresh)
    assert app.settings["verified_ph_reference_runs"] == []
    assert app.settings["measured_ph_response_calibration"] == {}
    assert h._solubility_vars["forced_ph_target"].get() == "8.0"
    assert h._solubility_vars["carbonate_target_ph"].get() == "8.0"


def test_tile_reflow_uses_card_minimum_width(app):
    """Prove wide cards reflow into separate rows with production geometry logic.

    Uses lightweight widget measurements and returns None without GUI/files.
    Distinct card widths catch overlap that a viewport-only breakpoint misses.
    """
    positions = []
    host = SimpleNamespace(
        winfo_width=lambda: 900, grid_columnconfigure=lambda *args, **kwargs: None
    )
    cards = [
        SimpleNamespace(
            winfo_reqwidth=lambda: 620, grid=lambda **kwargs: positions.append(kwargs)
        )
        for _ in range(2)
    ]
    h = SimpleNamespace(
        _sol_workflow_tile_layouts=[dict(host=host, cards=cards)],
        _sol_tile_columns_for_width=lambda width: 2,
    )
    app.UnifiedApp._refresh_sol_workflow_tile_layouts(h)
    assert [position["row"] for position in positions] == [0, 1]
    assert all(position["column"] == 0 for position in positions)


def test_guard_continuation_uses_selected_gas_mass(app):
    """Verify guard pressure-to-mass conversions honor the selected CO2 isotope.

    Uses real native/fallback pressure solvers and local payloads; returns None.
    No settings change. Equal mole inventories must scale with gas molar mass.
    """
    _harness, form, params = setup_plan(app)
    form["params"] = params
    row = dict(
        peak_pressure_psi=700,
        trough_pressure_psi=0,
        mean_temperature_c=28.4,
        selected_moles=1.0,
    )
    normal = app._replay_anchor_continuation(
        dict(cycle_transfer=[row], gas_molar_mass=44.0095), form, remaining_co2_g=120.0
    )
    isotope = app._replay_anchor_continuation(
        dict(cycle_transfer=[row], gas_molar_mass=45.002), form, remaining_co2_g=120.0
    )
    assert isotope["remaining_co2_g"] == pytest.approx(120.0)
    assert isotope["full_cycle_co2_g"] / normal["full_cycle_co2_g"] == pytest.approx(
        45.002 / 44.0095
    )


def test_manual_marker_metrics_produce_live_transfer_rows(app, monkeypatch):
    """Check manual-cycle metrics provide the same measured schema used live.

    Uses synthetic pressure/temperature arrays with the Python fallback forced.
    Returns None and changes only isolated backend/settings fixtures. Validates
    measured bounds and temperatures instead of relying on total-only summaries.
    """
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    cycles = [
        dict(peak_idx=0, trough_idx=2, peak=700, trough=20, delta_P=680),
        dict(peak_idx=3, trough_idx=5, peak=650, trough=30, delta_P=620),
    ]
    metrics = app.UnifiedApp._compute_cycle_metrics_from_segmentation(
        SimpleNamespace(),
        dict(cycles=cycles, total_drop=1300, selection_mode="Manual-only"),
        app.np.arange(6) / 24,
        app.np.array([700, 300, 20, 650, 250, 30]),
        app.np.full(6, 30.0),
        10,
        1,
        1,
        1,
        False,
        data_ctx=dict(
            volume=1.49, a_const=3.592, b_const=0.04267, gas_molar_mass=44.0095
        ),
    )
    rows = metrics["cycle_transfer"]
    assert len(rows) == 2
    assert [row["peak_pressure_psi"] for row in rows] == [700, 650]
    assert [row["trough_pressure_psi"] for row in rows] == [20, 30]
    assert all(row["mean_temperature_c"] == 30.0 for row in rows)


def test_workspace_clear_discards_all_run_drafts_and_cycles(app, monkeypatch):
    """Exercise the owning reset path with populated outgoing run caches.

    Takes isolated fixtures and returns None. Uses optional-widget substitutes,
    allowing the actual reset to clear markers, measured payloads and pending
    planning state without starting Tk or touching user settings.
    """
    monkeypatch.setattr(app, "settings", {})
    h = SimpleNamespace(
        _update_cycle_solubility_widgets=lambda *args, **kwargs: None,
        _invalidate_auto_title_datetime_cache=lambda: None,
        _cycle_trace_marker_store={"old": {"peaks": [1]}},
        _workflow_input_states={"Analysis": {"reaction_final_ph": "11.3"}},
        _real_cycle_analysis_payload={"old": True},
        _live_planning_form={"old": True},
        _auto_peaks={1, 2},
    )
    app.UnifiedApp._clear_workspace_state(h)
    assert h._real_cycle_analysis_payload is None
    assert h._live_planning_form is None
    assert h._workflow_input_states == {}
    assert h._cycle_trace_marker_store == {}
    assert h._auto_peaks == set()
