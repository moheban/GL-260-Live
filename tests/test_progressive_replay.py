"""Exercise saved next-cycle guidance, restart persistence and run isolation."""

import copy
import json
from types import SimpleNamespace

import pytest
from test_replay_mass_continuation import real_cycles

pytest_plugins = ("test_reaction_endpoint_calibration",)


def advance(app, state, count, remaining=500.0, basis="recipe"):
    """Advance a local replay using real gas solvers and synthetic observations.

    Accepts app, mutable state, cycle count, remaining grams and input signature.
    Returns display text and issued guidance; changes state only. Solver failures
    propagate, making the check cover production pressure metadata.
    """
    payload = real_cycles(app)
    rows = payload["cycle_transfer"]
    rows.extend(dict(rows[-1], cycle_id=index) for index in range(5, count + 1))
    rows = rows[:count]
    payload["cycle_transfer"] = rows
    recommendation = app._replay_anchor_continuation(
        payload,
        {
            "reaction_target_ph": 11.4,
            "params": SimpleNamespace(headspace_volume_l=1.49, temperature_c=28.4),
        },
        remaining_co2_g=remaining,
    )
    dashboard = {
        "actual_cycle_series": [
            dict(
                row,
                temperature_c=row["mean_temperature_c"],
                co2_cycle_g=row["selected_moles"] * app.SOL_MW_CO2,
            )
            for row in rows
        ]
    }
    result = {
        "analysis_charge_recommendation": recommendation,
        "analysis_input_signature": basis,
        "analysis_cycle_signature": str(count),
        "timeline": rows,
    }
    text = app.UnifiedApp._advance_replay_history(
        SimpleNamespace(), state, result, dashboard
    )
    return text, recommendation


def test_progression_preserves_issued_charge(app):
    """Compare a fifth real cycle to its frozen forecast and issue cycle six.

    Uses local state only; assertions cover repeat renders, restart JSON,
    completed targets and preserved calculated Analysis values.
    """
    state = {"replay": {"status": "requested"}}
    text, recommendation = advance(app, state, 4)
    issued = copy.deepcopy(state["replay"]["recommendations"][0])
    assert "cycle 5" in text
    assert issued["charge_psig"] == recommendation["full_charge_psig"]
    assert issued["expected_co2_g"] == recommendation["full_cycle_co2_g"]
    advance(app, state, 4, remaining=200.0)
    assert len(state["replay"]["recommendations"]) == 1
    assert state["replay"]["recommendations"][0] == issued
    state = json.loads(json.dumps(state))
    text, _ = advance(app, state, 5, remaining=200.0)
    history = state["replay"]["recommendations"]
    assert len(history) == 2
    assert history[0]["charge_psig"] == issued["charge_psig"]
    assert history[0]["comparison"]["status"] == "compared"
    assert history[0]["comparison"]["peak_pressure_psi_delta"] == pytest.approx(
        481 - issued["charge_psig"]
    )
    assert "Cycle 5:" in text and "vs saved" in text and "cycle 6" in text
    assert len(state["replay"]["analysis_snapshots"]) == 2
    assert len(state["replay"]["analysis_snapshots"][0]["analysis"]["timeline"]) == 4
    advance(app, state, 5, remaining=200.0)
    assert len(state["replay"]["analysis_snapshots"]) == 2
    text, _ = advance(app, state, 6, remaining=0.0)
    assert len(history) == 2
    assert "no additional CO2" in text


def test_partial_and_changed_source(app, monkeypatch):
    """Preserve partial forecasts and flag changed observations without rebasing.

    Mutates only local fixtures. Missing source cycles suspend comparison and
    cannot issue an earlier-cycle forecast; asserts no activation without replay.
    """
    state = {"replay": {"status": "requested"}}
    _, recommendation = advance(app, state, 4, remaining=5.0)
    issued = state["replay"]["recommendations"][0]
    assert issued["charge_psig"] == recommendation["partial_charge_psig"]
    assert issued["expected_co2_g"] == pytest.approx(5.0)
    saved = issued["charge_psig"]
    issued["source_cycles"][0]["peak_pressure_psi"] += 1
    text, _ = advance(app, state, 5)
    assert issued["comparison"]["status"] == "source_changed"
    assert issued["charge_psig"] == saved
    assert "source cycles changed" in text
    advance(app, state, 3)
    assert len(state["replay"]["recommendations"]) == 2
    inactive = {}
    assert advance(app, inactive, 4)[0] == ""
    assert inactive == {}
    stopped = {"replay": {"status": "requested"}}
    advance(app, stopped, 4, remaining=5)
    text, _ = advance(app, stopped, 4, remaining=0, basis="target reached")
    assert "Saved recommendation for cycle 5:" not in text
    assert stopped["replay"]["recommendations"][0]["withdrawn"]
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    _, fallback = advance(app, {"replay": {}}, 4, remaining=5.0)
    for field in (
        "full_charge_psig",
        "partial_charge_psig",
        "full_cycle_co2_g",
        "partial_cycle_co2_g",
    ):
        assert fallback[field] == pytest.approx(recommendation[field])


def test_batch_capture_restore_isolates_replay(app):
    """Round-trip replay state through real batch capture/restore without Tk.

    Uses a local settings mapping; asserts legacy batches clear outgoing history
    and saved state is copied rather than aliased. No files or UI are changed.
    """
    key = app.SOL_WORKFLOW_COMPARISON_STATE_SETTINGS_KEY
    settings = {key: {"replay": {"status": "requested"}}}
    harness = SimpleNamespace(
        _settings_dict=lambda: settings,
        _resolve_workflow_model_keys=lambda _: ("pitzer", "pitzer", True),
        _workflow_model_setting_keys=lambda name: (
            app.UnifiedApp._workflow_model_setting_keys(None, name)
        ),
    )
    captured = app.UnifiedApp._batch_collect_analysis_state(harness)
    app.UnifiedApp._batch_apply_analysis_state(harness, {})
    assert key not in settings
    app.UnifiedApp._batch_apply_analysis_state(harness, captured)
    assert settings[key] == captured[key]
    settings[key]["replay"]["status"] = "ready"
    assert captured[key]["replay"]["status"] == "requested"


def test_calibration_revision_keeps_original(app):
    """Retain the original forecast while selecting revised pre-cycle guidance.

    Changes only local input-signature fixtures. Verifies optional calibration
    can revise pending pressure without replacing an issued historical record.
    """
    state = {"replay": {"status": "requested"}}
    advance(app, state, 4)
    original = copy.deepcopy(state["replay"]["recommendations"][0])
    text, _ = advance(app, state, 4, remaining=5, basis="calibrated recipe")
    history = state["replay"]["recommendations"]
    assert len(history) == 2
    assert history[0]["superseded"]
    assert history[0]["recommendation"] == original["recommendation"]
    assert text.count("Saved recommendation for cycle 5:") == 1
    advance(app, state, 5, remaining=0, basis="calibrated recipe")
    assert history[1]["comparison"]["status"] == "compared"
    assert history[0]["comparison"]["status"] == "awaiting_cycle"


def test_replay_click_then_analysis_advances_widgets(app):
    """Exercise the real replay callback and Analysis completion wiring headlessly.

    Uses production pressure metadata and local UI sinks; verifies an ordinary
    Analysis render continues tracking, compares cycle five and avoids rearming
    the optional measured-mass prompt. Does not write files or construct Tk.
    """
    state = {"planning_baseline": {}}
    saved, displayed = [], []
    harness = SimpleNamespace(
        _workflow_comparison_state=lambda: state,
        _save_workflow_comparison_state=lambda value: saved.append(
            copy.deepcopy(value)
        ),
        _get_cycle_payload_for_workflow=lambda _: {},
        _analysis_maybe_migrate_persisted_result=lambda value: (value, False),
        _analysis_required_co2_var=SimpleNamespace(set=displayed.append),
        _dbg=lambda *args: None,
        _update_analysis_dashboard=lambda *args, **kwargs: None,
        _apply_carbonate_forecast_summary=lambda *args, **kwargs: None,
        _apply_cycle_timeline_render_payload_staged=lambda *args, **kwargs: None,
    )
    harness._advance_replay_history = lambda *args: (
        app.UnifiedApp._advance_replay_history(harness, *args)
    )

    def render(count):
        """Render one completed local Analysis result with real charge guidance."""
        temporary = {"replay": {"status": "requested"}}
        advance(app, temporary, count)
        result = temporary["replay"]["analysis_snapshots"][0]["analysis"]
        rows = result["timeline"]
        dashboard = {
            "actual_cycle_series": [
                dict(
                    row,
                    temperature_c=row["mean_temperature_c"],
                    co2_cycle_g=row["selected_moles"] * app.SOL_MW_CO2,
                )
                for row in rows
            ],
            "replay_cycle_series": rows,
        }
        harness._apply_analysis_runtime_payload = lambda _: dashboard
        result["timeline_render_payload"] = {"tree_rows": []}
        app.UnifiedApp._update_cycle_solubility_widgets(
            harness, result, workflow_key="Analysis"
        )

    render(4)
    assert "replay" not in state
    harness._run_analysis_scenario = lambda **kwargs: render(4)
    app.UnifiedApp._replay_planning_on_real_cycles(harness)
    assert harness._replay_mass_prompt_pending
    assert len(state["replay"]["recommendations"]) == 1
    harness._replay_mass_prompt_pending = False
    render(5)
    assert not harness._replay_mass_prompt_pending
    assert len(state["replay"]["recommendations"]) == 2
    assert "Cycle 5:" in displayed[-1] and "vs saved" in displayed[-1]
    assert len(saved[-1]["replay"]["analysis_snapshots"]) == 2


def test_replay_saves_only_active_batch(app, tmp_path):
    """Persist a forecast, reopen JSON and retain unrelated batch/input state.

    Uses real comparison save and batch normalization with a temporary profile.
    I/O failures propagate through assertions; restore transitions write nothing.
    """
    path = tmp_path / "profile.json"
    document = {
        "active_batch": "A",
        "batches": {
            "A": {"payload": {"batch_analysis_state": {"custom": 7}}},
            "B": {"payload": {"batch_analysis_state": {"custom": 9}}},
        },
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    settings = {}
    harness = SimpleNamespace(
        _settings_dict=lambda: settings,
        _sanitize_value_for_settings=lambda value: value,
        _schedule_save_settings=lambda: None,
        _resolve_current_workspace_profile=lambda **_: ("Profile", path),
        _read_profile_document_silent=lambda _: (
            json.loads(path.read_text(encoding="utf-8")),
            None,
        ),
        _batch_document=lambda value: app.UnifiedApp._batch_document(None, value),
        _profile_timestamp=lambda: "now",
    )

    harness._write_profile_document = lambda *args, **kwargs: (
        app.UnifiedApp._write_profile_document(harness, *args, **kwargs)
    )
    state = {"version": "v1", "replay": {"status": "requested"}}
    advance(app, state, 4)
    app.UnifiedApp._save_workflow_comparison_state(harness, state)
    saved = json.loads(path.read_text(encoding="utf-8"))
    key = app.SOL_WORKFLOW_COMPARISON_STATE_SETTINGS_KEY
    assert saved["batches"]["A"]["payload"]["batch_analysis_state"][key] == state
    assert saved["batches"]["A"]["payload"]["batch_analysis_state"]["custom"] == 7
    assert saved["batches"]["B"] == document["batches"]["B"]
    assert saved["payload"] == saved["batches"]["A"]["payload"]
    harness._batch_transition = True
    before = path.read_text(encoding="utf-8")
    app.UnifiedApp._save_workflow_comparison_state(harness, {})
    assert path.read_text(encoding="utf-8") == before
