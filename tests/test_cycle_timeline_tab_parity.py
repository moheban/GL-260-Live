"""Focused timeline tab callback checks without importing unrelated application code."""

import os
import textwrap
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

import matplotlib
import pytest

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg

pytest_plugins = ("test_reaction_endpoint_calibration",)

SOURCE = Path(__file__).resolve().parents[1] / "GL-260 Data Analysis and Plotter.py"


@pytest.mark.parametrize("formats", [["svg"], ["png", "pdf", "svg"]])
def test_svg_callback(app, monkeypatch, tmp_path, formats):
    """Run the real shared Save As callback with a timeline figure and SVG selection.

    Uses a temporary directory and simulated dialog controls. Writes a real SVG;
    returns None and lets callback or file-validation failures propagate.
    """
    source = SOURCE.read_text(encoding="utf-8-sig")
    start = source.index("        def _save_selected_formats():")
    end = source.index("        # Closure captures _add_plot_tab state", start + 10)
    callback = textwrap.dedent(source[start:end])
    figures = []
    original = app.Figure.__init__

    def capture_figure(fig, *args, **kwargs):
        """Record figures constructed by the real timeline builder.

        Inputs mirror Matplotlib construction; returns None. Records local figure
        references only, and lets constructor failures propagate.
        """
        original(fig, *args, **kwargs)
        figures.append(fig)

    build = app.UnifiedApp._build_cycle_timeline_export_figure

    def build_with_current_axis_helpers(host, *args, **kwargs):
        """Supply the current y-range dependency to the older render harness.

        Inputs mirror the real builder; returns its figure. Adds the production
        range method to the local harness only, preserving actual render errors.
        """
        host._cycle_timeline_resolved_ylim = (
            app.UnifiedApp._cycle_timeline_resolved_ylim.__get__(host)
        )
        return build(host, *args, **kwargs)

    monkeypatch.setattr(
        app.UnifiedApp,
        "_build_cycle_timeline_export_figure",
        build_with_current_axis_helpers,
    )
    monkeypatch.setattr(app.Figure, "__init__", capture_figure)
    app._regression_test_cycle_timeline_preview_legend_is_draggable()
    fig = figures[-1]
    canvas = FigureCanvasAgg(fig)
    errors = []
    host = SimpleNamespace(
        _compute_output_dimensions=lambda *args: (11, 8.5),
        _is_advanced_plot_tab=lambda frame: False,
        _resolve_generated_profile_export_figure=lambda **kw: (fig, False, True),
        _get_export_dpi=lambda: 150,
        _transfer_plot_legend_positions=app.UnifiedApp._transfer_plot_legend_positions.__get__(
            object()
        ),
        _show_operation_splash=lambda *args, **kw: None,
        _update_operation_splash=lambda **kw: None,
        _hide_operation_splash=lambda **kw: None,
    )
    ns = dict(
        self=host,
        fig=fig,
        canvas=canvas,
        frame=object(),
        plot_key="fig_cycle_timeline_tab",
        plot_id="fig_cycle_timeline",
        title="Cycle Speciation Timeline",
        plot_profile={},
        _persist_plot_export_formats=lambda: None,
        _selected_formats=lambda: formats,
        format_specs={fmt: (fmt.upper(), f"*.{fmt}") for fmt in formats},
        filedialog=SimpleNamespace(
            asksaveasfilename=lambda **kw: str(tmp_path / "plot.svg")
        ),
        messagebox=SimpleNamespace(showerror=lambda *args: errors.append(args)),
        _sanitize_figure_text_artists=lambda fig: None,
        Mapping=Mapping,
        os=os,
    )
    exec(compile(callback, str(SOURCE), "exec"), ns)
    ns["_save_selected_formats"]()
    assert not errors, errors
    assert "<svg" in (tmp_path / "plot.svg").read_text(encoding="utf-8")
    for fmt in formats:
        assert (tmp_path / f"plot.{fmt}").stat().st_size > 100


@pytest.mark.parametrize("elements_changed", [False, True])
def test_preview_manual_placement_is_final(app, monkeypatch, elements_changed):
    """Preserve both preview legends after close, including element-driven rebuilds.

    Uses real close/capture/apply methods through the existing rendered harness.
    Adds layout and generated-tab lifecycle observers; returns None. Mutates only
    transient figures and monkeypatched class methods; assertions expose drift.
    """
    original = app.UnifiedApp._close_cycle_timeline_plot_preview_window
    events = []
    snapshots = []

    def close_with_observers(host, *args, **kwargs):
        """Attach lifecycle observers to the real rendered close harness.

        Inputs are the harness and close event; returns None. Simulates a tab
        rebuild and records layout attempts without opening Tk; errors propagate.
        """
        host._sol_cycle_spec_fig = host._sol_cycle_spec_ax.figure
        host._cycle_timeline_preview_elements_changed = elements_changed
        host._plot_elements_trace_behavior_signature = lambda plot_id: ("trace",)

        def repair_layout(*args, **kwargs):
            """Simulate automatic repair replacing a manual legend location.

            Accepts verification arguments; returns None and records mutation.
            This callback must not run during manual close transfer.
            """
            events.append("repair")
            host._planning_timeline_legend.set_loc((0.01, 0.99))

        def rebuild_elements(*args, **kwargs):
            """Simulate element sync rebuilding the generated timeline tab.

            Accepts sync options and returns None. Clears session legend state
            to verify close restores captured preview placement after rebuilding.
            """
            events.append("elements")
            host._cycle_timeline_legend_loc_overrides = {"top": None, "bottom": None}

        def sync_generated(*args, **kwargs):
            """Record the final role locations passed to the generated tab.

            Accepts sync options, returns None, and appends a detached snapshot;
            malformed state raises normally for the outer assertion to inspect.
            """
            events.append("legends")
            snapshots.append(dict(host._cycle_timeline_legend_loc_overrides))

        host._run_cycle_timeline_layout_manager_verification = repair_layout
        host._sync_cycle_timeline_visible_surfaces_from_persisted_state = (
            rebuild_elements
        )
        host._sync_cycle_timeline_generated_tab_from_persisted_state = sync_generated
        original(host, *args, **kwargs)

    monkeypatch.setattr(
        app.UnifiedApp,
        "_close_cycle_timeline_plot_preview_window",
        close_with_observers,
    )
    app._regression_test_cycle_timeline_preview_close_syncs_legend_to_display()
    assert events == (["elements", "legends"] if elements_changed else ["legends"])
    assert snapshots == [{"top": (0.23, 0.41), "bottom": (0.62, 0.18)}]


def test_generated_tab_can_reclaim_profile_margin(app):
    """Correct measured new-tab whitespace without changing embedded authority.

    Uses a transient timeline figure with an oversized configured margin. Returns
    None; real renderer measurements must show less whitespace and no shrinking
    axes. Layout changes remain figure-local; failures propagate normally.
    """
    fig = app.Figure(figsize=(9.5, 6))
    app.FigureCanvasAgg(fig)
    top = fig.add_subplot(211)
    bottom = fig.add_subplot(212)
    third = bottom.twinx()
    top.plot([1, 2, 3], [24, 36, 42], label="NaOH (%)")
    (ph,) = bottom.plot([1, 2, 3], [8.2, 8.5, 8.7], label="Equilibrium pH")
    (co2,) = third.plot([1, 2, 3], [1.2, 1.6, 2.1], label="CO2 uptake")
    bottom.set_xlabel("Cycle")
    for axis, role in zip(
        (top, bottom, third), ("primary", "right", "third"), strict=True
    ):
        axis._gl260_axis_role = role
    top.legend()._cycle_timeline_legend_role = "top"
    legend = third.legend(
        [ph, co2],
        ["Equilibrium pH", "CO2 uptake"],
        loc="upper left",
        bbox_to_anchor=(0, -0.04, 1, 0.2),
        borderaxespad=0,
        mode="expand",
        ncol=2,
        fontsize=8,
    )
    legend._cycle_timeline_legend_role = "bottom"
    legend._cycle_timeline_bottom_wide_under_xaxis = True
    legend._cycle_timeline_bbox_to_anchor_axes = (0, -0.04, 1, 0.2)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_layout_mode = "display"
    manager = app.PlotLayoutManager(
        fig,
        mode="display",
        baseline_margins={"left": 0.08, "right": 0.88, "top": 0.90, "bottom": 0.44},
        margins_authoritative=True,
    )
    manager.register_axes(top, bottom, third)
    manager.register_artist("xlabel", bottom.xaxis.get_label())
    manager.register_artist("plot_legend_bottom", legend)
    fig._gl260_layout_manager = manager
    manager.solve(max_passes=1, allow_draw=False)
    assert (
        app._layout_health_authoritative_timeline_bottom(fig, "display", manager)
        == 0.44
    )
    fig._gl260_cycle_timeline_generated_tab = True
    assert (
        app._layout_health_authoritative_timeline_bottom(fig, "display", manager)
        is None
    )

    def whitespace():
        """Measure the lowest bottom-band artist in points using the real renderer.

        Takes no inputs and returns float points; draws this local figure. Missing
        bounds raise normally so geometry cannot silently pass unmeasured.
        """
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        bounds = [
            app._layout_health_bbox_in_fig(fig, legend, renderer),
            app._layout_health_bbox_in_fig(fig, bottom.xaxis.get_label(), renderer),
            app._layout_health_axis_ticklabels_bbox(fig, bottom.xaxis, renderer),
        ]
        return min(box.y0 for box in bounds if box is not None) * 6 * 72

    before = whitespace()
    width_before = top.get_position().width
    height_before = top.get_position().y1 - bottom.get_position().y0
    result = app.layout_health_autofix(
        fig,
        "fig_cycle_timeline",
        "display",
        {
            "layout_health_autofix_enabled": True,
            "layout_health_max_passes": 4,
            "layout_health_min_gap_pts": 8,
            "layout_health_max_gap_pts": 28,
            "layout_health_max_timeline_bottom_whitespace_pts": 24,
        },
    )
    assert result["applied"]
    assert result["timeline_horizontal_whitespace"]["applied"]
    assert top.get_position().width > width_before
    assert whitespace() < before - 1
    assert top.get_position().y1 - bottom.get_position().y0 >= height_before - 1e-4
    assert fig.subplotpars.bottom == pytest.approx(manager._baseline_bottom)
    app.plt.close(fig)


@pytest.mark.parametrize("location", ["upper right", "lower left", None])
def test_inside_or_hidden_legend_does_not_reserve_bottom_band(app, location):
    """Reclaim new-tab whitespace while preserving internal legend settings.

    Takes the application fixture and an inside location or None for no legend.
    Returns None; creates only transient Agg figures and raises on layout drift.
    Repeated solves verify that draggable legends do not accumulate whitespace.
    """
    fig = app.Figure(figsize=(17, 8.5))
    app.FigureCanvasAgg(fig)
    top = fig.add_subplot(211)
    bottom = fig.add_subplot(212)
    third = bottom.twinx()
    for axis, role in zip(
        (top, bottom, third), ("primary", "right", "third"), strict=True
    ):
        axis._gl260_axis_role = role
    bottom.plot([1, 6], [16, 11], label="Equilibrium pH")
    bottom.set_xlabel("Cycle")
    legend = bottom.legend(loc=location) if location else None
    if legend is not None:
        legend._cycle_timeline_legend_role = "bottom"
        legend.set_draggable(True)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_cycle_timeline_generated_tab = True
    manager = app.PlotLayoutManager(
        fig,
        mode="display",
        baseline_margins={"left": 0.08, "right": 0.92, "top": 0.90, "bottom": 0.44},
        margins_authoritative=True,
    )
    manager.register_axes(top, bottom, third)
    manager.register_artist("xlabel", bottom.xaxis.get_label())
    if legend is not None:
        manager.register_artist("plot_legend_bottom", legend)
    fig._gl260_layout_manager = manager
    manager.solve(max_passes=1, allow_draw=False)
    original_loc = legend._loc if legend is not None else None
    policy = {
        "layout_health_autofix_enabled": True,
        "layout_health_max_passes": 4,
        "layout_health_max_timeline_bottom_whitespace_pts": 24,
    }
    try:
        for _ in range(2):
            result = app.layout_health_autofix(
                fig, "fig_cycle_timeline", "display", policy
            )
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            label_box = app._layout_health_bbox_in_fig(
                fig, bottom.xaxis.get_label(), renderer
            )
            assert 0 <= label_box.y0 * 8.5 * 72 <= 25, (
                result,
                fig.subplotpars.bottom,
                manager._baseline_bottom,
            )
            assert fig.subplotpars.bottom < 0.15
            assert manager._baseline_bottom == pytest.approx(fig.subplotpars.bottom)
            if legend is not None:
                assert legend._loc == original_loc
                assert legend.get_draggable()
                assert not getattr(
                    legend, "_cycle_timeline_bottom_wide_under_xaxis", False
                )
    finally:
        app.plt.close(fig)


@pytest.mark.parametrize("mode", ["display", "export"])
def test_timeline_layout_repairs_clipped_ylabels_and_resize(app, mode):
    """Reserve edge clearance for both timeline y-labels and retain it on solve.

    Inputs are the application fixture and layout mode. Returns None; renders
    temporary figures, changes canvas width and label padding, and checks actual
    bounds. Failures propagate and the figure is always closed; no settings change.
    """
    fig = app.Figure(figsize=(17, 8.5))
    app.FigureCanvasAgg(fig)
    top = fig.add_subplot(211)
    bottom = fig.add_subplot(212)
    third = bottom.twinx()
    for axis, role in zip(
        (top, bottom, third), ("primary", "right", "third"), strict=True
    ):
        axis._gl260_axis_role = role
    top.set_ylabel("Sodium species (%)", fontsize=11, labelpad=10)
    bottom.set_ylabel(
        "Equilibrium / corrected / reference pH", fontsize=15, labelpad=36
    )
    bottom.set_xlabel("Cycle")
    third.set_ylabel("Cycle CO$_2$ uptake (g)", fontsize=11, labelpad=12)
    legend = bottom.legend([app.Line2D([], [])], ["Equilibrium pH"], loc="upper right")
    legend._cycle_timeline_legend_role = "bottom"
    legend.set_draggable(True)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_cycle_timeline_generated_tab = True
    manager = app.PlotLayoutManager(
        fig,
        mode=mode,
        baseline_margins={"left": 0.02, "right": 0.98, "top": 0.9, "bottom": 0.12},
        margins_authoritative=True,
    )
    manager.register_axes(top, bottom, third)
    manager.register_artist("plot_legend_bottom", legend)
    fig._gl260_layout_manager = manager
    try:
        manager.solve(max_passes=1, allow_draw=False)
        fig.canvas.draw()
        assert bottom.yaxis.label.get_window_extent(fig.canvas.get_renderer()).x0 < 0
        for width in (17, 9.5):
            fig.set_size_inches(width, 8.5)
            # Alternate the limiting left label after resize so either subplot
            # must determine the common left margin rather than only the first.
            if width == 9.5:
                top.yaxis.labelpad = 48
            result = app.layout_health_autofix(
                fig, "fig_cycle_timeline", mode, {"layout_health_max_passes": 3}
            )
            assert result["timeline_horizontal_whitespace"]["applied"]
            assert (
                "timeline_left_label_edge_clearance_low"
                in result["timeline_horizontal_whitespace"]["detected_issues"]
            )
            manager.solve(max_passes=1, allow_draw=False)
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            for axis in (top, bottom, third):
                bounds = axis.yaxis.label.get_window_extent(renderer)
                assert bounds.x0 / fig.dpi * 72 >= 9.5
                assert (fig.bbox.width - bounds.x1) / fig.dpi * 72 >= 9.5
            assert manager._baseline_left == pytest.approx(fig.subplotpars.left)
            assert manager._baseline_right == pytest.approx(fig.subplotpars.right)
            assert legend._loc == 1
            assert legend.get_draggable()
    finally:
        app.plt.close(fig)


def test_timeline_cached_verification_checks_label_edges_without_legend(app):
    """Verify clipped labels despite an unchanged signature and hidden legends.

    Takes the app fixture and returns None. Uses production probe/verification
    methods on a local host, mutates only an Agg figure, and closes it even when
    renderer or assertion failures propagate. No settings are persisted.
    """
    fig = app.Figure(figsize=(9.5, 6))
    app.FigureCanvasAgg(fig)
    axis = fig.add_subplot(111)
    axis._gl260_axis_role = "primary"
    axis.set_ylabel("Sodium species (%)", fontsize=14, labelpad=30)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_cycle_timeline_generated_tab = True
    manager = app.PlotLayoutManager(
        fig,
        mode="display",
        baseline_margins={"left": 0.02, "right": 0.9, "top": 0.9, "bottom": 0.12},
        margins_authoritative=True,
    )
    manager.register_axes(axis)
    fig._gl260_layout_manager = manager
    host = SimpleNamespace(
        _get_cycle_plot_prefs=lambda: {},
        _cycle_timeline_layout_manager_policy=lambda prefs: {},
        _cycle_timeline_layout_signature=lambda *args, **kwargs: "unchanged",
        _cycle_timeline_display_layout_signature="unchanged",
        _dbg=lambda *args: None,
    )
    host._cycle_timeline_overlap_metrics = (
        app.UnifiedApp._cycle_timeline_overlap_metrics.__get__(host)
    )
    host._dbg_cycle_timeline_overlap_checkpoint = (
        lambda fig, **kwargs: host._cycle_timeline_overlap_metrics(fig)
    )
    try:
        manager.solve(max_passes=1, allow_draw=False)
        probe = host._cycle_timeline_overlap_metrics(fig)
        assert not probe["has_conflict"]
        assert not probe["bottom_band_whitespace_high"]
        assert probe["axis_label_edge_clearance_low"]
        result = app.UnifiedApp._run_cycle_timeline_layout_manager_verification(
            host, fig, mode="display"
        )
        assert not result["signature_changed"]
        assert result["health_result"]["timeline_horizontal_whitespace"]["applied"]
        fig.canvas.draw()
        bounds = axis.yaxis.label.get_window_extent(fig.canvas.get_renderer())
        assert bounds.x0 / fig.dpi * 72 >= 9.5
    finally:
        app.plt.close(fig)
