"""Check shared chemistry selections and Analysis input collection end to end."""

from types import SimpleNamespace

import pytest
from test_analysis_without_anchor import Value

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.fixture
def shared_app(app, monkeypatch):
    """Return a headless production-method harness with isolated scalar inputs.

    Uses pytest fixtures; creates no windows and writes no settings. Missing
    production attributes raise normally so broken collector dependencies surface.
    """
    for name in ("StringVar", "BooleanVar", "DoubleVar"):
        monkeypatch.setattr(app.tk, name, Value)

    class Harness(app.UnifiedApp):
        """Use real collectors and model callbacks without starting Tk."""

        def __init__(self):
            """Initialize isolated settings, model controls and Analysis inputs."""
            self.settings = {}
            self.workflow = "Analysis"
            self._sol_model_key = "debye_huckel_full"
            self._workflow_model_display_map = {
                model.label: model.key for model in app.list_speciation_models()
            }
            self._sol_model_display_map = self._workflow_model_display_map
            self._sol_model_var = Value()
            controls = {
                "spec_var": Value(),
                "ph_var": Value(),
                "use_same_var": Value(True),
            }
            self._workflow_model_vars = dict.fromkeys(
                ("Planning", "Analysis", "Reprocessing"), controls
            )
            self._solubility_vars = {
                key: Value(value)
                for key, value in {
                    "water_mass_g": "2200",
                    "solution_volume_l": "2.51",
                    "temperature_c": "28.26626958",
                    "reaction_naoh_mass_g": "1100",
                    "mass_naoh_g": "1100",
                    "mass_na_hco3_g": "",
                    "reaction_solution_volume_l": "2.51",
                    "reaction_co2_charged_g": "656.9",
                    "reaction_target_ph": "11.4",
                    "analysis_total_vessel_volume_l": "4",
                }.items()
            }
            self._solubility_field_meta = {}
            self._sol_mode_var = Value("naoh_reaction")
            self._carbonate_mode_enabled_var = Value(True)
            self._carbonate_target_ph_var = Value("11.4")
            self._sync_planning_mass()

        def __getattr__(self, key):
            """Raise for absent attributes rather than delegating into Tcl."""
            raise AttributeError(key)

        def _active_sol_input_guide(self):
            """Return the real Analysis guide and metadata without a notebook."""
            meta = app.SOL_WORKFLOW_TEMPLATES[self.workflow]
            key = meta["guide_mode"]
            return self.workflow, key, app.SOL_MODE_INPUT_GUIDE[key], meta

        def _workflow_uses_trace_temperature(self, workflow):
            """Return manual-temperature mode for the supplied workflow."""
            return False

        def _helper_spec_complete(self, spec):
            """Leave detailed numeric validation to the production collector."""
            return True

        def _get_cycle_payload_for_workflow(self, workflow):
            """Return a synthetic imported cycle marker, without persistence."""
            return {"cycle_transfer": [{"cycle_id": 1}]}

        def _analysis_anchor_editor_collect_rows(self):
            """Return no pH anchors, matching the user's unanchored import."""
            return []

        def _schedule_save_settings(self):
            """Suppress persistence for this local harness; return None."""

        def _refresh_sol_model_info(self):
            """Suppress the legacy description widget; return None."""

    return Harness()


def test_selected_model_reaches_every_workflow_and_analysis_water(app, shared_app):
    """Exercise selector callbacks and the real collector with entered water.

    Takes the app/harness, returns None and mutates only in-memory controls.
    Assertions expose lost model selection or discarded shared solvent quantities.
    """
    h = shared_app
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    h._workflow_model_vars["Planning"]["spec_var"].set(model.label)
    h._on_select_workflow_spec_model("Planning")
    for workflow in ("Planning", "Analysis", "Reprocessing"):
        assert h._resolve_workflow_model_keys(workflow) == (model.key, model.key, True)
    form = h._collect_solubility_form_data()
    assert form["model_key"] == model.key
    assert form["params"].water_mass_g == 2200
    assert form["params"].solution_volume_l == 2.51
    assert form["params"].volume_l() == 2.51
    assert form["headspace_volume_l"] == pytest.approx(1.49)
    h._sol_model_var.set(app.get_speciation_model("debye_huckel_full").label)
    h._on_select_sol_model()
    assert h._collect_solubility_form_data()["model_key"] == "debye_huckel_full"


def test_distinct_ph_choice_and_frozen_run_survive_shared_changes(app, shared_app):
    """Preserve explicit pH selection and historical snapshots across live edits.

    Uses in-memory model controls and a frozen form; returns None. No chemistry
    or disk is modified; assertions expose accidental rewriting of frozen runs.
    """
    h = shared_app
    h._sync_workflow_model_state(
        "Analysis",
        spec_key="naoh_co2_pitzer_hmw",
        ph_key="debye_huckel_full",
        use_same=False,
    )
    frozen = h._collect_solubility_form_data()
    h._sync_workflow_model_state(
        "Planning", spec_key="debye_huckel_full", use_same=True
    )
    assert h._resolve_workflow_model_keys("Analysis", frozen) == (
        "naoh_co2_pitzer_hmw",
        "debye_huckel_full",
        False,
    )


def test_carbonate_mass_and_volume_stay_editable(app, shared_app):
    """Verify both measured carbonate quantities remain editable with either basis.

    Inputs are the app and harness; captures widget configuration locally and
    returns None. No Tk or disk side effects; assertions expose disabled inputs.
    """
    states = {}
    shared_app._solvent_mode_var = Value("mass")
    shared_app._solubility_field_meta = {
        key: {
            "entry": SimpleNamespace(
                configure=lambda key=key, **kw: states.update({key: kw})
            )
        }
        for key in ("water_mass_g", "solution_volume_l")
    }
    shared_app._apply_solvent_basis_state()
    assert all(value["state"] == "normal" for value in states.values())


def test_input_edit_discards_cached_missing_water_form(shared_app):
    """Ensure real input observers invalidate pre-edit forms used by imports.

    Takes the headless app; captures the installed Tk trace and invokes it as a
    water edit would. Returns None; no persistence or frozen result is changed.
    """
    h = shared_app
    callbacks = []
    variable = SimpleNamespace(
        trace_add=lambda event, callback: callbacks.append(callback)
    )
    h._sol_last_form_data = {"workflow_key": "Analysis", "water_mass_g": None}
    h._register_solubility_observer(variable)
    callbacks[0]("water_mass_g", "", "write")
    assert h._sol_last_form_data is None
    assert h._collect_solubility_form_data()["params"].water_mass_g == 2200


def test_visible_isotope_and_recipe_restore_five_charge_reference(
    app, shared_app, monkeypatch
):
    """Route live shared inputs through the reference-aware real Planning solver.

    Takes app/harness/patch fixtures; models the confirmed five-charge batch with
    stale ordinary-CO2 settings but a live isotope selection. Confirms four full
    doses and a fifth partial, plus Python/native routing consistency. Only local
    forms and temporarily patched backend state change; solver failures propagate.
    """
    from test_verified_ph_planning import reference_run

    h = shared_app
    h.workflow = "Planning"
    record = reference_run(app)
    h.settings.update(verified_ph_reference_runs=[record], vdw_gas_molar_mass=44.0095)
    h.v_gas_molar_mass = Value(45.002)
    h._planning_charge_pressures_var = Value("730,689.3,664.4,480.8,721.6")
    h._solubility_vars.update(
        {
            key: Value(value)
            for key, value in {
                "mass_naoh_g": "1100",
                "planning_total_vessel_volume_l": "4",
                "planning_cycle_delta_p_psi": "730",
                "planning_headspace_pressure_high_psi": "730",
                "planning_stop_co2_added_g": "3000",
                "planning_stop_ph": "11.4",
                "headspace_pco2_atm": "0.0004",
                "headspace_kh_m_per_atm": "0.033",
            }.items()
        }
    )
    h._sync_workflow_model_state(
        "Planning", spec_key="naoh_co2_pitzer_hmw", use_same=True
    )
    form = h._collect_solubility_form_data()
    assert form["gas_molar_mass"] == 45.002
    result = h._generate_planning_cycle_payload(
        form, SimpleNamespace(params=form["params"])
    )
    rows = result["cycle_transfer"]
    assert result["verified_reference"]["reference_id"] == record["reference_id"]
    assert len(rows) == 5
    assert all(not row["is_partial_charge"] for row in rows[:-1])
    assert rows[-1]["is_partial_charge"]
    assert rows[-1]["ph_after"] == pytest.approx(11.4, abs=1e-5)
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    fallback = h._generate_planning_cycle_payload(
        dict(form), SimpleNamespace(params=form["params"])
    )
    assert fallback["total_moles_vdw"] == pytest.approx(
        result["total_moles_vdw"], rel=1e-6
    )
    print(
        "Shared reference run:",
        len(rows),
        "charges;",
        result["carbonate_forecast"]["estimated_cycles"],
        "equivalent cycles",
    )
