"""Verify the Planning measurement action is available before or after guard."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_startup_release_restore import load_function

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("cycle_count", [1, 3])
@pytest.mark.parametrize("choose_ph", [True, False])
def test_measurement_action_accepts_any_completed_cycle(cycle_count, choose_ph):
    """Exercise pH and cumulative-mass dialogs for arbitrary completed cycles.

    Accepts cycle count and measurement type; invokes the production action with
    isolated UI stubs. Asserts the measurement interval and preserves payload and
    guidance when entry is cancelled. Returns None; assertion errors propagate.
    """
    dialogs = SimpleNamespace(
        askyesnocancel=Mock(return_value=choose_ph),
        showinfo=Mock(),
        showerror=Mock(),
    )
    entry = SimpleNamespace(askfloat=Mock(return_value=None))
    namespace = {
        "copy": SimpleNamespace(deepcopy=lambda value: dict(value)),
        "messagebox": dialogs,
        "simpledialog": entry,
    }
    action = load_function("_prompt_planning_guard_measurement", namespace, method=True)
    payload = {"cycle_transfer": [{} for _ in range(cycle_count)]}
    app = SimpleNamespace(
        _real_cycle_analysis_payload=payload,
        _live_planning_form={},
        _live_planning_solver_inputs=object(),
        _planning_guard_continuation="existing guidance",
    )
    action(app)
    assert f"cycle {cycle_count}" in dialogs.askyesnocancel.call_args.args[0]
    prompt = entry.askfloat.call_args.args[1]
    assert (
        f"after cycle {cycle_count}" if choose_ph else f"all {cycle_count} completed"
    ) in prompt
    assert app._real_cycle_analysis_payload is payload
    assert app._planning_guard_continuation == "existing guidance"
    dialogs.showinfo.assert_not_called()
    dialogs.showerror.assert_not_called()


@pytest.mark.parametrize("legacy", [False, True])
def test_restored_plan_accepts_verified_mass(app, monkeypatch, legacy):
    """Replan after real mass entry using JSON-restored solver parameters.

    Accepts isolated app/patch fixtures and a legacy-format flag. Runs the
    production mass dialog callback, calibration, debounce and Planning generator.
    Stubs UI and worker dispatch only; asserts typed inputs and preserved uptake.
    Returns None; chemistry or assertion failures propagate without user I/O.
    """
    from test_planning_partial_endpoint import setup_plan

    h, form, params = setup_plan(app)
    form["params"] = params
    h._live_planning_form = form
    h._sanitize_value_for_settings = (
        app.UnifiedApp._sanitize_value_for_settings.__get__(h)
    )
    saved = app.UnifiedApp._collect_planning_workspace(h)
    saved = json.loads(json.dumps(saved))
    if legacy:
        saved["form"]["params"] = str(params)
    h._live_planning_form = app.UnifiedApp._restore_planning_form(h, saved["form"])
    h._current_solubility_workflow = lambda: "Planning"
    h._live_planning_solver_inputs = app.UnifiedApp._prepare_solver_inputs(
        h, h._live_planning_form
    )
    h._real_cycle_analysis_payload = dict(
        cycle_payload_origin="real_identified_cycle_analysis",
        cycle_transfer=[
            dict(
                cycle_id=1,
                peak_pressure_psi=711.5,
                trough_pressure_psi=31.5,
                mean_temperature_c=30.0,
            )
        ],
    )
    h._set_cycle_payload_for_workflow = Mock()
    callbacks, projections = [], []
    h.after = lambda delay, callback: callbacks.append(callback) or "pending"

    def project(snapshot, solver):
        """Run the real generator with scheduled inputs and capture its result.

        Takes a form dict and typed solver inputs; returns None. Mutates the
        local projections list, propagating generation errors for the test.
        """
        snapshot["planning_completed_cycles"] = h._real_cycle_analysis_payload[
            "cycle_transfer"
        ]
        snapshot["planning_measured_headspace_l"] = h._real_cycle_analysis_payload[
            "replay_mass_calibration"
        ]["headspace_volume_l"]
        projections.append(h._generate_planning_cycle_payload(snapshot, solver))

    h._schedule_planning_projection = project
    monkeypatch.setattr(app.messagebox, "askyesnocancel", lambda *a, **kw: False)
    errors = Mock()
    monkeypatch.setattr(app.messagebox, "showerror", errors)
    monkeypatch.setattr(app.simpledialog, "askfloat", lambda *a, **kw: 120.0)
    monkeypatch.setattr(
        app.UnifiedApp, "_refresh_input_reaction_calculated_values", lambda self: None
    )
    app.UnifiedApp._prompt_planning_guard_measurement(h)
    assert len(callbacks) == 1
    callbacks.pop()()
    errors.assert_not_called()
    assert h._live_planning_solver_inputs.params == params
    assert projections[0]["cycle_transfer"][0]["selected_mass_g"] == pytest.approx(
        120.0
    )
    assert projections[0]["cycle_transfer"][0]["completed"] is True


def test_planning_parameter_restore_rejects_executable_values(app):
    """Reject expressions in legacy parameters without evaluating profile code.

    Takes an isolated app fixture; returns None. Supplies a nested constructor
    call and expects ValueError. Performs no UI, settings or filesystem writes.
    """
    with pytest.raises(ValueError, match="Saved Planning parameters"):
        app.UnifiedApp._restore_planning_form(
            SimpleNamespace(), {"params": "SolubilityInputs(mass_na_hco3_g=float('1'))"}
        )
