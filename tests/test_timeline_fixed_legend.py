"""Exercise fixed timeline legend creation and layout-health recovery."""

from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("rows", [1, 2])
@pytest.mark.parametrize("mode", ["display", "export"])
def test_fixed_legend_layout(app, rows, mode):
    """Build fixed legends through real layout paths for the requested row count.

    app isolates settings; rows selects wrapping; mode selects display/export.
    Returns None, mutates a local Agg figure, and raises assertions on missing,
    clipped or overlapping legends.
    """
    prefs = {
        "bottom_legend_center_below_xlabel": True,
        "timeline_bottom_legend_wrap": True,
        "timeline_bottom_legend_rows": rows,
    }
    host = SimpleNamespace(_cycle_plot_prefs=prefs, _get_cycle_plot_prefs=lambda: prefs)
    for name in dir(app.UnifiedApp):
        if "timeline" in name and callable(getattr(app.UnifiedApp, name)):
            setattr(host, name, getattr(app.UnifiedApp, name).__get__(host))
    fig = app.Figure(figsize=(12, 7))
    canvas = app.FigureCanvasAgg(fig)
    top, bottom = fig.subplots(2, sharex=True)
    third = bottom.twinx()
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_cycle_timeline_generated_tab = mode == "export"
    for axis, role in zip(
        (top, bottom, third), ("primary", "right", "third"), strict=True
    ):
        axis._gl260_axis_role = role
    top.plot([1, 2], [70, 60], label="NaOH (%)")
    bottom.set_xlabel("Cycle")
    for label in ("Equilibrium pH", "Corrected pH", "Reference pH"):
        bottom.plot([1, 2], [16, 12], label=label)
    third.plot([1, 2], [136, 20], label="Cycle CO2 uptake (g)")
    manager = app.PlotLayoutManager(
        fig,
        mode=mode,
        margins_authoritative=True,
        baseline_margins={
            "left": 0.08,
            "right": 0.88,
            "top": 0.9,
            "bottom": 0.32 if mode == "export" else 0.12,
        },
    )
    manager.register_axes(top, bottom, third)
    manager.register_artist("xlabel", bottom.xaxis.label)
    fig._gl260_layout_manager = manager
    legends = host._build_cycle_timeline_subplot_legends(
        fig=fig,
        ax=top,
        ax2=bottom,
        ax3=third,
        show_main_legend=True,
    )
    legend = legends["bottom"]
    assert legend is not None
    # Removal/visibility changes must be detected independently of discovery.
    if rows == 1:
        legend.remove()
    else:
        legend.set_visible(False)
    canvas.draw()
    result = app.layout_health_autofix(fig, "fig_cycle_timeline", mode, {})
    canvas.draw()
    bbox = app._layout_health_bbox_in_fig(fig, legend, canvas.get_renderer())
    xlabel = app._layout_health_bbox_in_fig(
        fig, bottom.xaxis.label, canvas.get_renderer()
    )
    assert legend in third.get_children()
    assert legend.get_visible()
    assert bbox.y0 >= 0
    assert bbox.x0 >= 0 and bbox.x1 <= 1
    assert bbox.y1 < xlabel.y0, result
    assert legend._loc == 9, result
    assert "timeline_bottom_legend_missing" in result["detected_issues"]
    assert "timeline_bottom_legend_missing" not in result["issues"]
    assert bbox.y0 * fig.get_size_inches()[1] * 72 <= 28
    fig.set_size_inches(10, 6)
    manager.solve(max_passes=1, allow_draw=False)
    canvas.draw()
    renderer = canvas.get_renderer()
    bbox = app._layout_health_bbox_in_fig(fig, legend, renderer)
    xlabel = app._layout_health_bbox_in_fig(fig, bottom.xaxis.label, renderer)
    assert bbox.y0 >= 0 and bbox.y1 < xlabel.y0
    assert legend._loc == 9


def test_cycle_zero_snapshot_and_fallback(app, monkeypatch):
    """Check pre-uptake chemistry and cycle counts with native and Python routing.

    Fixtures isolate model routing. Returns None, constructs transient results,
    and raises on baseline drift, missing metadata or completed-cycle changes.
    """
    model = app.get_speciation_model("naoh_co2_pitzer_hmw")
    params = app.SolubilityInputs(
        mass_na_hco3_g=0,
        water_mass_g=2510,
        solution_volume_l=2.51,
        temperature_c=25,
        headspace_volume_l=1.38,
    )
    context = dict(
        workflow_key="Analysis",
        naoh_mass_g=1100,
        solution_volume_l=2.51,
        temperature_c=25,
        target_ph=11.4,
        carbonate_mode_enabled=True,
    )
    cycles = [dict(cycle_id=1, selected_moles=2.0)]
    result = app.solubility_simulate_cycle_timeline(
        params,
        cycles,
        model=model,
        ph_model=model,
        reaction_context=context,
    )
    assert not result["errors"]
    assert result["total_cycles"] == len(result["timeline"]) == 1
    initial = result["initial_conditions"]
    assert initial["cycle_id"] == 0 and initial["co2_mass_g"] == 0
    assert initial["ledger_naoh_remaining_mol"] == pytest.approx(1100 / app.SOL_MW_NAOH)
    assert initial["ledger_na2co3_mol"] == 0
    assert initial["ledger_nahco3_mol"] == 0
    assert initial["ph"] > result["timeline"][0]["ph"]
    rows = app._normalize_cycle_timeline_for_render(result["timeline"])
    plot_rows = app._cycle_timeline_plot_rows(rows)
    assert [row["cycle_id"] for row in plot_rows] == [0, 1]
    assert app._cycle_timeline_plot_rows(plot_rows) == plot_rows
    assert rows[0]["cycle_id"] == 1
    assert app._python_cycle_timeline_normalize_core(plot_rows)[0]["cycle_id"] == 0
    assert app._normalize_cycle_timeline_for_render(plot_rows)[0]["cycle_id"] == 0
    backend = app._load_rust_backend()
    if backend is not None:
        # The installed extension may still use its historical Cycle 0 numbering;
        # the public normalization boundary must preserve the explicit baseline.
        native_rows = backend.cycle_timeline_normalize_core(plot_rows)
        assert len(native_rows) == len(plot_rows)
        with monkeypatch.context() as native_patch:
            native_patch.setattr(app, "_current_rust_backend_mode", lambda: "rust")
            assert (
                app._normalize_cycle_timeline_for_render(plot_rows)[0]["cycle_id"] == 0
            )
    sodium = app.UnifiedApp._resolve_cycle_timeline_sodium_speciation_series(
        SimpleNamespace(),
        plot_rows,
        workflow_key="Analysis",
    )
    assert sodium["naoh_pct"][0] == pytest.approx(100)
    monkeypatch.setattr(
        app, "_rust_pitzer_solve_total_carbon_core", lambda *a, **k: None
    )
    fallback = app.solubility_simulate_cycle_timeline(
        params,
        cycles,
        model=model,
        ph_model=model,
        reaction_context=context,
    )
    assert not fallback["errors"]
    assert fallback["initial_conditions"]["ph"] == pytest.approx(
        initial["ph"], abs=1e-4
    )
    assert fallback["total_added_mass_g"] == pytest.approx(result["total_added_mass_g"])


@pytest.mark.parametrize(
    "name",
    [
        "_regression_test_cycle_timeline_bottom_legend_fixed_center_mode",
        "_regression_test_cycle_timeline_display_bottom_legend_wide_under_xaxis",
        "_regression_test_cycle_timeline_export_preview_bottom_legend_wide_under_xaxis",
    ],
)
def test_existing_legend_modes(app, monkeypatch, name):
    """Check fixed and wide display/export behavior outside the repaired path.

    app isolates settings; name selects an existing production harness. Returns
    None, creates transient figures, and propagates geometry assertions.
    """
    build = app.UnifiedApp._build_cycle_timeline_export_figure

    def build_with_axis_helper(host, *args, **kwargs):
        """Supply the production range helper omitted by the legacy harness.

        Takes the original builder arguments and returns its real figure. Adds
        one method to the local harness only; rendering failures still propagate.
        """
        host._cycle_timeline_resolved_ylim = (
            app.UnifiedApp._cycle_timeline_resolved_ylim.__get__(host)
        )
        return build(host, *args, **kwargs)

    # The older local harness predates the range-helper dependency. Use the same
    # production-method adapter as test_cycle_timeline_tab_parity.py.
    monkeypatch.setattr(
        app.UnifiedApp, "_build_cycle_timeline_export_figure", build_with_axis_helper
    )
    getattr(app, name)()
