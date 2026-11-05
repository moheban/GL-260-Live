"""Verify observed reaction heating informs Planning gas inventory and cycle count."""

from types import SimpleNamespace

import pytest
from test_planning_partial_endpoint import setup_plan

from ph_anchor_calibration import compatible_cycle_temperatures

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_heated_charges_require_fifth_cycle(app, monkeypatch):
    """Reproduce the saved 3.87-cycle overestimate of gas delivered per charge.

    Uses real Planning chemistry and inventory with the saved recipe, headspace
    and measured thermal history. Returns None; all settings are local and the
    backend override is temporary. Assertions expose premature endpoint claims,
    mutated headspace/pH calibration, or native/Python divergence.
    """
    temperatures = [
        29.17740560292315,
        44.11760435571656,
        47.6786084381938,
        47.015054602183945,
        29.641100420926378,
    ]
    harness, form, params = setup_plan(
        app,
        mass_naoh_g=1104.0,
        reaction_naoh_mass=1104.0,
        water_mass_g=2200.0,
        reaction_solution_volume=2.5,
        planning_total_vessel_volume_l=3.68176860138,
        planning_charge_pressures_psig="785,770,755,740,725,710",
    )
    params = app.replace(
        params,
        water_mass_g=2200.0,
        solution_volume_l=2.5,
        temperature_c=25.433013204531026,
        headspace_volume_l=1.18176860138,
    )
    harness.settings = {"vdw_gas_molar_mass": 45.002}
    ambient = harness._generate_planning_cycle_payload(
        dict(form), SimpleNamespace(params=params)
    )
    assert ambient["carbonate_forecast"]["estimated_cycles"] == pytest.approx(
        3.872719094, abs=0.001
    )
    record = dict(
        naoh_mass_g=1101.68,
        water_mass_g=2200.0,
        solution_volume_l=2.5,
        temperature_c=params.temperature_c,
        gas_molar_mass=44.0095,
        model_key="different model",
        cycle_temperatures_c=temperatures,
        points=[[12.385, -1.535]],
    )
    harness.settings["measured_ph_response_calibration"] = record
    actual_form = dict(form)
    actual = harness._generate_planning_cycle_payload(
        actual_form, SimpleNamespace(params=params)
    )
    rows = actual["cycle_transfer"]
    assert len(rows) == 5
    assert 4 < actual["carbonate_forecast"]["estimated_cycles"] < 5
    assert (
        rows[3]["cumulative_co2_mass_g"]
        < actual["carbonate_forecast"]["estimated_total_co2_g"]
    )
    assert actual["total_moles_vdw"] == pytest.approx(
        ambient["total_moles_vdw"], abs=1e-6
    )
    assert actual["effective_headspace_volume_l"] == pytest.approx(
        params.headspace_volume_l
    )
    assert actual_form["ph_response_points"] == []
    assert actual_form["planning_cycle_temperatures_c"] == pytest.approx(temperatures)
    assert rows[-1]["ph_after"] == pytest.approx(11.4, abs=1e-5)
    for row, temperature in zip(rows, temperatures, strict=True):
        assert row["mean_temperature_c"] == pytest.approx(temperature)
        inventory = app._python_carbonate_pressure_drop_inventory_core(
            high_psig=row["peak_pressure_psi"],
            delta_psig=row["delta_pressure_psi"],
            headspace_volume_l=params.headspace_volume_l,
            temperature_c=temperature,
        )
        assert row["selected_moles"] == pytest.approx(inventory["dose_mol"])
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    fallback = harness._generate_planning_cycle_payload(
        dict(form), SimpleNamespace(params=params)
    )
    assert len(fallback["cycle_transfer"]) == 5
    assert fallback["total_moles_vdw"] == pytest.approx(
        actual["total_moles_vdw"], abs=1e-6
    )
    print(
        "Thermal correction:",
        ambient["carbonate_forecast"]["estimated_cycles"],
        "->",
        actual["carbonate_forecast"]["estimated_cycles"],
        "cycles; first four g:",
        rows[3]["cumulative_co2_mass_g"],
    )


def test_thermal_compatibility_and_baseline_shift():
    """Reject unrelated/malformed histories and shift valid Celsius profiles.

    Uses local mappings only, returns None, and raises assertion failures for
    incorrect recipe/volume/temperature gates or mutation of the stored profile.
    """
    context = dict(
        naoh_mass_g=1104.0,
        water_mass_g=2200.0,
        temperature_c=26.0,
        headspace_volume_l=1.18,
    )
    record = dict(context, temperature_c=25.0, cycle_temperatures_c=[30.0, 45.0])
    assert compatible_cycle_temperatures(record, context) == [31.0, 46.0]
    assert record["cycle_temperatures_c"] == [30.0, 45.0]
    for change in (
        {"water_mass_g": 4000},
        {"naoh_mass_g": 1500},
        {"headspace_volume_l": 2},
        {"temperature_c": 40},
        {"cycle_temperatures_c": [30, None]},
        {"cycle_temperatures_c": [30, float("nan")]},
        {"cycle_temperatures_c": []},
    ):
        assert compatible_cycle_temperatures(dict(record, **change), context) == []
