"""Focused checks for overlapping timeline renders and model-owned CO2 targets."""

from types import MethodType, SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration", "test_analysis_without_anchor")


@pytest.mark.parametrize("python_only", [False, True])
def test_pitzer_dose_target_matches_forward_ph(app, monkeypatch, python_only):
    """Verify the reported recipe's inverse against native and fallback chemistry.

    Uses grams, liters and Celsius from the saved recipe, without reading or
    changing user settings. Returns None; assertions expose dose/pH disagreement.
    """
    if python_only:
        monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    context = dict(
        naoh_mass_g=1103.0,
        water_mass_g=2100.0,
        solution_volume_l=2.5,
        temperature_c=29.804158191473388,
    )
    target = app._model_co2_target_guidance(model, context, 11.2, 45.0095)
    print("verified target grams:", target["target_total_co2_g"])
    assert 620 < target["target_total_co2_g"] < 650
    ph, _species = model.predict_planning_ph(
        planning_context=context,
        cumulative_co2_moles=target["target_total_co2_mol"],
        cycle_index=0,
    )
    assert ph == pytest.approx(11.2, abs=1e-6)
    guidance = app.analyze_bicarbonate_reaction(
        naoh_mass_g=1103.0,
        co2_charged_g=630.2264310440647,
        solution_volume_l=2.5,
        measured_ph=None,
        slurry_ph=None,
        target_ph=11.2,
        temperature_c=context["temperature_c"],
        use_temp_adjusted_constants=True,
        dose_model=model,
        dose_context=context,
        gas_molar_mass=45.0095,
    )
    assert guidance["recommended_co2_g"] < 5
    assert guidance["simulation_curve"][0]["total_co2_g"] == 630.2264310440647
    preview = SimpleNamespace(
        _sol_reaction_eval_payload=guidance["evaluation"],
        _sol_sim_slider_label=SimpleNamespace(set=lambda value: None),
        _render_sol_simulation_plot=lambda: None,
    )
    app.UnifiedApp._on_sol_sim_slider(preview, str(guidance["recommended_co2_g"]))
    assert preview._sol_sim_slider_preview["ph"] == pytest.approx(11.2, abs=1e-6)
    ordinary = app._model_co2_target_guidance(model, context, 11.2, app.SOL_MW_CO2)
    assert ordinary["target_total_co2_mol"] == target["target_total_co2_mol"]
    assert ordinary["target_total_co2_g"] < target["target_total_co2_g"]


def test_transferred_cycles_use_same_target_in_timeline_and_dashboard(app, harness):
    """Run the production Analysis worker for the six-cycle reported recipe.

    Uses the isolated worker fixture with grams/liters/Celsius, mutating only
    its in-memory inputs. Returns None; errors and cross-surface disagreement
    fail assertions. User settings and measured source files remain untouched.
    """
    harness.form.update(
        reaction_naoh_mass=1103.0, reaction_solution_volume=2.5, reaction_target_ph=11.2
    )
    harness.form["params"] = app.replace(
        harness.form["params"],
        water_mass_g=2100.0,
        solution_volume_l=2.5,
        temperature_c=29.804158191473388,
    )
    total = 630.2264310440647
    payload = dict(
        cycle_payload_origin="real_identified_cycle_analysis",
        total_moles_vdw=total / 45.0095,
        gas_molar_mass=45.0095,
        cycle_transfer=[
            dict(
                cycle_id=i,
                selected_moles=total / 45.0095 / 6,
                peak_pressure_psi=733.0,
                trough_pressure_psi=-7.5,
                mean_temperature_c=29.804158191473388,
            )
            for i in range(1, 7)
        ],
    )
    harness._run_cycle_solubility_simulation(payload=payload, workflow_key="Analysis")
    assert not harness.errors
    rows = harness.result["timeline"]
    summary = harness.result["analysis_dashboard"]["summary"]
    assert len(rows) == 6
    assert summary["co2_required_for_target_ph_g"] == pytest.approx(634.78967, abs=0.01)
    assert rows[-1]["co2_to_target_g"] == pytest.approx(634.78967 - total, abs=0.01)


@pytest.mark.parametrize("partial", [False, True])
def test_latest_timeline_refresh_owns_queued_rows(app, partial):
    """Overlap queued renders before/after a chunk and require only latest rows.

    Uses an in-memory widget and callback queue; no Tk windows/files. Returns
    None and raises assertions for duplicate rows or stale completion callbacks.
    """

    class Tree:
        """Minimal mutable tree supporting the production chunk insertion API."""

        def __init__(self):
            """Initialize an empty row list; no external side effects."""
            self.rows = []

        def get_children(self):
            """Return current row handles without mutation."""
            return list(self.rows)

        def delete(self, child):
            """Remove the given row handle; raise if it is absent."""
            self.rows.remove(child)

        def insert(self, parent, position, *, values):
            """Append supplied display values; ignore layout arguments."""
            self.rows.append(values)

        def winfo_exists(self):
            """Return a live-widget flag without side effects."""
            return True

    queue, finished = [], []
    harness = SimpleNamespace(after=lambda delay, callback: queue.append(callback))
    tree = Tree()
    apply = app.UnifiedApp._apply_cycle_timeline_tree_rows_in_chunks
    rows = [{"cycle": i} for i in range(1, 7)]
    apply(
        harness,
        tree,
        rows,
        ["cycle"],
        chunk_size=2,
        on_complete=lambda: finished.append("old"),
    )
    if partial:
        queue.pop(0)()
    apply(
        harness,
        tree,
        rows,
        ["cycle"],
        chunk_size=2,
        on_complete=lambda: finished.append("new"),
    )
    while queue:
        queue.pop(0)()
    assert tree.rows == [[str(i)] for i in range(1, 7)]
    assert sorted(finished) == ["new", "old"]

    lines = []
    harness._sol_cycle_callouts = SimpleNamespace(
        winfo_exists=lambda: True,
        yview=lambda: (0.0, 1.0),
        configure=lambda **kwargs: None,
        delete=lambda *args: lines.clear(),
        insert=lambda position, text: lines.append(text),
        see=lambda position: None,
        yview_moveto=lambda position: None,
    )
    finished.clear()
    apply_text = app.UnifiedApp._apply_cycle_callout_lines_in_chunks
    apply_text(
        harness,
        lines=["old"] * 6,
        chunk_size=2,
        on_complete=lambda: finished.append("old"),
    )
    if partial:
        queue.pop(0)()
    apply_text(
        harness,
        lines=["new"] * 6,
        chunk_size=2,
        on_complete=lambda: finished.append("new"),
    )
    while queue:
        queue.pop(0)()
    assert lines == ["new\n"] * 6
    assert sorted(finished) == ["new", "old"]

    for name in (
        "_set_timeline_action_state",
        "_toggle_cycle_tree_visibility",
        "_resize_cycle_timeline_tree",
        "_update_cycle_spec_view",
        "_refresh_cycle_comparison_explorer",
        "_refresh_sol_workflow_layout",
    ):
        setattr(harness, name, lambda *args, **kwargs: None)
    harness._sol_cycle_tree = tree
    harness._apply_cycle_timeline_tree_rows_in_chunks = MethodType(apply, harness)
    harness._apply_cycle_callout_lines_in_chunks = MethodType(apply_text, harness)
    staged = app.UnifiedApp._apply_cycle_timeline_render_payload_staged
    finished.clear()
    payload = dict(
        workflow="Planning",
        columns=["cycle"],
        tree_rows=rows,
        callout_lines=["old"] * 6,
    )
    staged(harness, payload, on_complete=lambda: finished.append("old"))
    if partial:
        queue.pop(0)()
    staged(
        harness,
        dict(payload, callout_lines=["new"] * 6),
        on_complete=lambda: finished.append("new"),
    )
    while queue:
        queue.pop(0)()
    assert tree.rows == [[str(i)] for i in range(1, 7)]
    assert lines == ["new\n"] * 6
    assert sorted(finished) == ["new", "old"]
