"""Integration checks for shared measured dosing and cross-tab progress."""

from types import SimpleNamespace

import pytest
from test_planning_partial_endpoint import setup_plan

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("python_only", [False, True])
def test_cycle_seven_uses_analysis_inventory(app, monkeypatch, python_only):
    """Compare actual Planning generation to Analysis continuation for six cycles.

    Uses the reported recipe, grams/liters/Celsius and a negative measured trough.
    Returns None; only isolated module state changes. Assertions expose historical
    dose replacement or pressure disagreement in native/fallback execution.
    """
    if python_only:
        monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    temperature = 29.804158191473388
    total = 630.2264310440647
    gas_mw = 45.0095
    h, form, params = setup_plan(
        app,
        mass_naoh_g=1103.0,
        reaction_naoh_mass=1103.0,
        water_mass_g=2100.0,
        reaction_solution_volume=2.5,
        carbonate_target_ph=11.2,
        planning_total_vessel_volume_l=2.75,
        planning_headspace_pressure_high_psi=733.0,
        planning_charge_pressures_psig=[733.0] * 20,
        gas_molar_mass=gas_mw,
    )
    params = app.replace(
        params,
        water_mass_g=2100.0,
        solution_volume_l=2.5,
        headspace_volume_l=0.25,
        temperature_c=temperature,
    )
    rows = [
        dict(
            cycle_id=i,
            selected_moles=total / gas_mw / 6,
            peak_pressure_psi=733.0,
            trough_pressure_psi=-7.5,
            mean_temperature_c=temperature,
        )
        for i in range(1, 7)
    ]
    form["planning_completed_cycles"] = rows
    payload = h._generate_planning_cycle_payload(form, SimpleNamespace(params=params))
    target = app._model_co2_target_guidance(
        app.get_speciation_model("naoh_co2_pitzer_hmw"),
        dict(
            naoh_mass_g=1103.0,
            water_mass_g=2100.0,
            solution_volume_l=2.5,
            temperature_c=temperature,
        ),
        11.2,
        gas_mw,
    )
    continuation = app._replay_anchor_continuation(
        dict(cycle_transfer=rows, gas_molar_mass=gas_mw),
        dict(form, params=params),
        remaining_co2_g=target["target_total_co2_g"] - total,
    )
    assert len(payload["cycle_transfer"]) == 7
    for actual, measured in zip(payload["cycle_transfer"][:6], rows, strict=True):
        assert actual["selected_moles"] == measured["selected_moles"]
    final = payload["cycle_transfer"][-1]
    assert final["trough_pressure_psi"] == -7.5
    assert final["peak_pressure_psi"] == pytest.approx(
        continuation["partial_charge_psig"], abs=0.002
    )
    assert (
        payload["carbonate_forecast"]["operator_dosing_plan"][
            "final_partial_charge_pressure_psig"
        ]
        == final["peak_pressure_psi"]
    )


def test_both_progress_hosts_receive_identical_rows(app, monkeypatch):
    """Capture renderer dispatch to prove both tabs share dosing rows.

    Inputs are isolated app/patch fixtures; returns None. No Tk, persistence or
    chemistry. Assertions cover completion, recorded uptake and planned dose.
    """
    calls = []
    monkeypatch.setattr(
        app.UnifiedApp,
        "_render_shared_progress_rows",
        lambda self, layout, rows: calls.append((layout, rows)),
    )
    h = SimpleNamespace(
        _planning_progress_layout={"host": "planning"},
        _analysis_progress_layout={"host": "analysis"},
        _refresh_sol_workflow_layout=lambda: None,
    )
    app.UnifiedApp._render_planning_progress_cards(
        h,
        {
            "operator_dosing_plan": {
                "full_cycle_schedule": [
                    dict(cycle_id=2, charge_pressure_psig=105.17, co2_g=4.56)
                ]
            }
        },
        [dict(peak_pressure_psi=733, trough_pressure_psi=-7.5, selected_mass_g=100)],
    )
    assert len(calls) == 2
    assert calls[0][1] is calls[1][1]
    assert calls[0][1][0]["completed"]
    assert calls[0][1][0]["co2_g"] == 100
    assert calls[0][1][1]["co2_g"] == 4.56


def test_accepted_analysis_replaces_shared_guidance(app, monkeypatch):
    """Publish accepted worker results into the common forecast and both tabs.

    Uses local mappings and renderer substitutes; returns None. Mutates only the
    harness. Assertions reject stale model-only pressure or dose state.
    """
    calls, text = [], []
    monkeypatch.setattr(
        app.UnifiedApp,
        "_render_planning_progress_cards",
        lambda self, forecast, measured: calls.append(forecast),
    )
    h = SimpleNamespace(
        _real_cycle_analysis_payload={
            "cycle_transfer": [dict(peak_pressure_psi=733, trough_pressure_psi=-7.5)]
        },
        _planning_latest_forecast={"operator_dosing_plan": {"old": True}},
        _planning_charge_plan_var=SimpleNamespace(set=text.append),
    )
    recommendation = dict(
        remaining_co2_g=4.56,
        full_cycles=0,
        full_charge_psig=733,
        full_cycle_co2_g=100,
        trough_psig=-7.5,
        partial_cycle_co2_g=4.56,
        partial_charge_psig=105.17,
        message="New analysis",
    )
    app.UnifiedApp._publish_analysis_charge_progress(h, recommendation)
    assert h._planning_guard_continuation == recommendation
    assert text == ["New analysis"]
    assert (
        calls[0]["operator_dosing_plan"]["final_partial_charge_pressure_psig"] == 105.17
    )
    assert calls[0]["operator_dosing_plan"]["max_final_partial_co2_g"] == 4.56


def test_ph_measurement_updates_analysis_owner(app, monkeypatch):
    """Require Planning pH entry to update the Analysis anchor and rerun its solve.

    Uses UI/chemistry substitutes with a real action callback. Returns None;
    changes only harness variables and captures the rerun arguments.
    """
    from unittest.mock import Mock

    values, reruns = [], []
    row = dict(selected_moles=1, peak_pressure_psi=733, trough_pressure_psi=-7.5)
    continuation = dict(
        full_cycles=0,
        full_charge_psig=733,
        trough_psig=-7.5,
        full_cycle_co2_g=100,
        partial_cycle_co2_g=4.56,
        partial_charge_psig=105.17,
        remaining_co2_g=4.56,
        message="Updated",
    )
    monkeypatch.setattr(app.messagebox, "askyesnocancel", lambda *a: True)
    monkeypatch.setattr(app.messagebox, "showerror", Mock())
    monkeypatch.setattr(app.simpledialog, "askfloat", lambda *a, **kw: 11.3)
    monkeypatch.setattr(app, "_replay_anchor_continuation", lambda *a: continuation)
    monkeypatch.setattr(
        app.UnifiedApp, "_render_planning_progress_cards", lambda *a: None
    )
    h = SimpleNamespace(
        _real_cycle_analysis_payload={"cycle_transfer": [row]},
        _live_planning_form={},
        _live_planning_solver_inputs=SimpleNamespace(
            params=SimpleNamespace(solution_volume_l=2.5)
        ),
        _analysis_anchor_editor_row_widgets=[
            dict(
                cycle_var=SimpleNamespace(get=lambda: "1"),
                ph_var=SimpleNamespace(set=values.append),
            )
        ],
        _run_cycle_solubility_simulation=lambda **kw: reruns.append(kw),
    )
    app.UnifiedApp._prompt_planning_guard_measurement(h)
    app.messagebox.showerror.assert_not_called()
    assert values == ["11.3"]
    assert reruns == [
        dict(payload=h._real_cycle_analysis_payload, workflow_key="Analysis")
    ]
