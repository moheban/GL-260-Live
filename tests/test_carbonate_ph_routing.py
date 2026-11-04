"""Verify carbonate pH uses the selected finite-inventory model and solvent basis."""

from dataclasses import replace

import pytest

pytest_plugins = ("test_analysis_without_anchor",)


def test_hmw_water_mass_owns_molality(app):
    """Entered water grams must set kg solvent even when liquid volume differs."""
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    assert model._water_ml_from_context(
        dict(water_mass_g=2200, solution_volume_l=2.51)
    ) == pytest.approx(2200)


@pytest.mark.parametrize("workflow", ["Planning", "Analysis"])
def test_hmw_carbonate_channels_match_selected_predictor(app, monkeypatch, workflow):
    """Compare public timeline pH channels with the selected model at equal uptake.

    Uses a concentrated finite batch; no UI or settings are written. A failure
    exposes replacement by fixed-pressure dissolution or another model.
    """
    monkeypatch.setattr(app, "_current_rust_backend_mode", lambda: "python")
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    context = dict(
        naoh_mass_g=1101.68,
        water_mass_g=2500,
        solution_volume_l=2.5,
        temperature_c=25,
        workflow_key=workflow,
        carbonate_mode_enabled=True,
    )
    params = app.SolubilityInputs(
        mass_na_hco3_g=0,
        water_mass_g=2500,
        solution_volume_l=2.5,
        headspace_volume_l=1.18746,
    )
    dose = 553.6 / app.SOL_MW_CO2
    expected, _ = model.predict_planning_ph(
        planning_context=context, cumulative_co2_moles=dose, cycle_index=1
    )
    result = app.solubility_simulate_cycle_timeline(
        params,
        [
            dict(
                cycle_id=1,
                selected_moles=dose,
                peak_pressure_psi=725.1,
                trough_pressure_psi=4.1,
                mean_temperature_c=25,
            )
        ],
        model=model,
        ph_model=model,
        reaction_context=context,
    )
    assert not result.get("errors")
    row = result["timeline"][-1]
    for key in ("calculated_ph", "equilibrium_ph", "solution_ph"):
        assert row[key] == pytest.approx(expected)


def test_real_analysis_worker_preserves_hmw_channels(app, harness):
    """Verify UI worker and dashboard keep HMW pH after real-cycle import."""
    from test_analysis_without_anchor import cycle_payload

    harness.form["params"] = replace(harness.form["params"], water_mass_g=2200)
    harness._run_cycle_solubility_simulation(
        payload=cycle_payload(), workflow_key="Analysis", notify=False
    )
    assert not harness.errors
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    expected, _ = model.predict_planning_ph(
        planning_context=dict(
            naoh_mass_g=1100, water_mass_g=2200, solution_volume_l=2.51
        ),
        cumulative_co2_moles=6,
        cycle_index=2,
    )
    row = harness.result["timeline"][-1]
    assert row["calculated_ph"] == pytest.approx(expected)
    normalized = app._python_cycle_timeline_normalize_core([row])[0]
    assert normalized["calculated_ph_raw_co2"] == pytest.approx(expected)


def test_native_and_python_carbonate_equivalence_is_continuous(app):
    """Check both kernels conserve charge/carbon through the old shortcut dip.

    Uses the real parameter database at the user batch concentration. The
    native wrapper may safely fall back for an older installed extension.
    """
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    sodium = 1101.68 / app.SOL_MW_NAOH / 2.5
    compact = app._compact_pitzer_params_for_rust(model._pitzer_params)
    import importlib.machinery
    import importlib.util
    import os

    native_path = os.environ.get("GL260_TEST_RUST_PATH")
    backend = None
    if native_path:
        loader = importlib.machinery.ExtensionFileLoader("gl260_rust_ext", native_path)
        spec = importlib.util.spec_from_loader("gl260_rust_ext", loader)
        backend = importlib.util.module_from_spec(spec)
        loader.exec_module(backend)
    values = []
    for ratio in (0.499999, 0.5, 0.500001):
        carbon = sodium * ratio
        baseline = app._python_pitzer_solve_total_carbon_core(
            total_carbon_m=carbon,
            total_sodium_m=sodium,
            pitzer_params=model._pitzer_params,
        )
        native = (
            backend.pitzer_solve_total_carbon_core(carbon, sodium, compact, 60)
            if backend is not None
            else app._rust_pitzer_solve_total_carbon_core(carbon, sodium, compact)
        )
        if native is not None:
            assert native["ph"] == pytest.approx(baseline["ph"], abs=1e-4)
        assert baseline["m_HCO3"] > 0
        assert baseline["m_CO2"] + baseline["m_HCO3"] + baseline[
            "m_CO3"
        ] == pytest.approx(carbon, rel=1e-5)
        assert baseline["m_HCO3"] + 2 * baseline["m_CO3"] + baseline["m_OH"] - baseline[
            "m_H"
        ] == pytest.approx(sodium, rel=1e-5)
        values.append(baseline["ph"])
    assert 10 < min(values) <= max(values) < 14
    assert max(values) - min(values) < 0.01


def test_verified_1345_anchor_preserves_5536_g(app):
    """Fit the confirmed pH observation without changing its measured uptake.

    Runs the existing shared calibration against the selected HMW baseline;
    the measured value is explicitly an anchor, not an independent prediction.
    """
    from ph_anchor_calibration import fit_response

    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    mol = 553.6 / app.SOL_MW_CO2
    context = dict(naoh_mass_g=1101.68, water_mass_g=2500, solution_volume_l=2.5)
    baseline, _ = model.predict_planning_ph(
        planning_context=context, cumulative_co2_moles=mol, cycle_index=4
    )
    predicted, points, records = fit_response(
        [mol], [baseline], [dict(cycle_index=1, measured_ph=13.45)]
    )
    assert predicted == pytest.approx([13.45])
    assert points[0][0] * app.SOL_MW_CO2 == pytest.approx(553.6)
    assert records[0]["residual_after"] == pytest.approx(0)


def test_utc_migration_timestamp_has_no_deprecation(app):
    """Migration stamps remain ISO UTC strings without deprecated UTC calls."""
    import warnings
    from datetime import datetime

    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        result = app.UnifiedApp._analysis_mark_low_ph_migration_completion(
            object(), {}, status="completed", note="test", recomputed=True
        )
    stamp = result["analysis_payload_migration"]["completed_utc"]
    assert stamp.endswith("Z")
    assert datetime.fromisoformat(stamp).utcoffset().total_seconds() == 0


def test_new_run_reads_visible_hmw_over_stale_form(app, harness):
    """A new run must not execute the Debye model retained in a prior form.

    Reproduces a visible Pitzer selection with an old Analysis form, using the
    real worker. Frozen historical form resolution remains separately tested.
    """
    from test_analysis_without_anchor import Value, cycle_payload

    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    harness._workflow_model_display_map = {model.label: model.key}
    harness._workflow_model_vars = {
        "Analysis": dict(
            spec_var=Value(model.label),
            ph_var=Value(model.label),
            use_same_var=Value(True),
        )
    }
    harness.form.update(
        model_key="debye_huckel_full",
        analysis_spec_model_key="debye_huckel_full",
        analysis_ph_model_key="debye_huckel_full",
    )
    harness._run_cycle_solubility_simulation(
        payload=cycle_payload(), workflow_key="Analysis", notify=False
    )
    assert not harness.errors
    assert harness.result["timeline"][-1]["calculated_ph"] > 12
    assert harness.form["analysis_ph_model_key"] == model.key


def test_saved_response_requires_matching_solvent_and_model_basis():
    """Reject obsolete residuals without deleting their measured observations."""
    from ph_anchor_calibration import compatible_points

    context = dict(
        naoh_mass_g=1101.68,
        solution_volume_l=2.5,
        temperature_c=25,
        water_mass_g=2500,
        ph_model_basis="water_mass_finite_carbonate_equilibrium",
    )
    record = dict(context, model_key="naoh_co2_pitzer_hmw", points=[(12.579, -1.24)])
    assert compatible_points(record, record["model_key"], context) == record["points"]
    assert not compatible_points(
        record, record["model_key"], dict(context, water_mass_g=2200)
    )
    assert not compatible_points(
        dict(record, ph_model_basis=None), record["model_key"], context
    )
