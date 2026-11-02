"""Exercise uncalibrated Analysis through the shared cycle worker and callbacks."""

from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


class Value:
    """In-memory Tk-variable substitute; no windows or persistent state."""

    def __init__(self, value=None, **kwargs):
        """Store an optional scalar value; ignore Tk-only arguments."""
        self.value = value

    def get(self):
        """Return the stored value without side effects."""
        return self.value

    def set(self, value):
        """Replace the stored scalar; return None."""
        self.value = value


@pytest.fixture
def harness(app, monkeypatch):
    """Build a headless real-worker harness with isolated settings and callbacks.

    Uses the application fixture and monkeypatch; returns an app subclass whose
    UI/file operations stay in memory. Real chemistry and runtime errors surface.
    """
    monkeypatch.setattr(app, "settings", {})
    for name in ("BooleanVar", "DoubleVar", "StringVar"):
        monkeypatch.setattr(app.tk, name, Value)

    class Harness(app.UnifiedApp):
        """Bind production methods while excluding Tk and disk persistence."""

        def __init__(self):
            """Initialize synthetic Analysis inputs, result slots and UI events."""
            self.settings = {}
            self._solubility_vars = {}
            self._sol_cycle_status_var = Value()
            self._replay_mass_prompt_pending = True
            self.prompts = []
            self.errors = []
            self.result = None
            self.form = dict(
                workflow_key="Analysis",
                model_key="naoh_co2_pitzer_hmw",
                analysis_spec_model_key="naoh_co2_pitzer_hmw",
                analysis_ph_model_key="naoh_co2_pitzer_hmw",
                reaction_naoh_mass=1100.0,
                reaction_solution_volume=2.51,
                reaction_target_ph=11.4,
                measured_ph_anchors=[],
                measured_ph_value=None,
                measured_ph_cycle_index=None,
                analysis_anchor_learning_enabled=False,
                carbonate_mode_enabled=True,
                carbonate_target_ph=11.4,
                params=app.SolubilityInputs(
                    mass_na_hco3_g=0,
                    solution_volume_l=2.51,
                    headspace_volume_l=1.49,
                    temperature_c=28.4,
                ),
            )
            self._sol_last_form_data = self.form
            self._task_runner = SimpleNamespace(submit=self.submit)

        def __getattr__(self, key):
            """Raise for absent attributes instead of delegating into Tcl."""
            raise AttributeError(key)

        def submit(self, name, worker, on_ok, on_err):
            """Execute the real worker and its matching callback synchronously."""
            try:
                result = worker()
            except Exception as exc:
                self.errors.append(exc)
                on_err(exc)
            else:
                on_ok(result)

        def _current_solubility_workflow(self):
            """Return the fixed Analysis workflow without reading UI state."""
            return "Analysis"

        def _collect_solubility_form_data(self):
            """Return local form inputs; no live widget reads."""
            return self.form

        def _set_cycle_result_for_workflow(self, workflow, result):
            """Store the worker output locally without persisting settings."""
            self.result = result

        def _update_cycle_solubility_widgets(self, result, **kwargs):
            """Complete a simulated render so production finalization runs."""
            kwargs["on_render_complete"]()

    h = Harness()
    for name in (
        "_ensure_rust_backend_for_workflow",
        "_complete_solubility_loading_phase",
        "_update_solubility_loading_phase",
        "_set_cycle_payload_for_workflow",
        "_maybe_auto_export_simulation_workbook",
        "_schedule_save_settings",
        "_dbg",
    ):
        setattr(h, name, lambda *args, **kwargs: None)
    h._begin_solubility_loading_phase = lambda **kwargs: 1
    h._wait_for_cycle_timeline_render_ready = lambda **kwargs: kwargs["on_ready"]()
    h.after_idle = lambda callback: callback()
    h._prompt_replay_consumed_mass = lambda: h.prompts.append("uptake")
    monkeypatch.setattr(
        app.messagebox, "showerror", lambda *args: h.errors.append(args)
    )
    return h


def cycle_payload():
    """Return two synthetic measured cycles in moles, PSIg and Celsius."""
    return {
        "cycle_payload_origin": "real_identified_cycle_analysis",
        "total_moles_vdw": 6.0,
        "gas_molar_mass": 44.0095,
        "cycle_transfer": [
            dict(
                cycle_id=index,
                selected_moles=3.0,
                peak_pressure_psi=730.0,
                trough_pressure_psi=0.0,
                mean_temperature_c=28.4,
            )
            for index in (1, 2)
        ],
    }


@pytest.mark.parametrize("python_only", [False, True])
@pytest.mark.parametrize("stale_correction", [False, True])
def test_unanchored_cycle_worker_completes_and_prompts(
    app, harness, monkeypatch, python_only, stale_correction
):
    """Prove real native-routed/Python runs retain pH and reach the replay prompt.

    All data is synthetic; missing anchors must not reuse a stale correction.
    Assertions cover row count, finite calculated pH, callback and error behavior.
    """
    if python_only:
        monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    harness._analysis_uptake_correction = (
        {
            "uptake_correction_mode": "fixed_uptake_ph_response",
            "co2_required_for_target_ph_g": 9999.0,
        }
        if stale_correction
        else None
    )
    harness._run_cycle_solubility_simulation(
        payload=cycle_payload(), workflow_key="Analysis", notify=False
    )
    assert not harness.errors
    assert len(harness.result["timeline"]) == 2
    assert all(
        app.math.isfinite(row["calculated_ph"]) for row in harness.result["timeline"]
    )
    summary = harness.result["analysis_dashboard"]["summary"]
    assert summary.get("co2_requirement_source") != "measured_ph_calibration"
    assert harness.prompts == ["uptake"]
    assert not harness._replay_mass_prompt_pending


def test_analysis_worker_failure_is_visible(app, harness, monkeypatch):
    """Inject a compute failure and require a dialog even for notify=False.

    No files or windows are created; pending uptake must be cleared on failure.
    """

    def fail(*args, **kwargs):
        """Raise a deterministic worker exception without changing data."""
        raise ValueError("test cycle failure")

    monkeypatch.setattr(app, "solubility_simulate_cycle_timeline", fail)
    harness._run_cycle_solubility_simulation(
        payload=cycle_payload(), workflow_key="Analysis", notify=False
    )
    assert isinstance(harness.errors[0], ValueError)
    assert "test cycle failure" in harness.errors[1][1]
    assert not harness.prompts
    assert not harness._replay_mass_prompt_pending
