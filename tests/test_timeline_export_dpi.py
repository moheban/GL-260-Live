"""Validate actual timeline file writes at preview and publication resolution."""

from types import SimpleNamespace

import pytest
from PIL import Image

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("headless", [False, True])
@pytest.mark.parametrize("fmt", ["png", "pdf", "svg"])
def test_fixed_legend_high_dpi_export(app, monkeypatch, tmp_path, headless, fmt):
    """Export attached/rebuilt figures through real PNG/PDF/SVG writers.

    Fixtures isolate settings and dialog output; headless selects a newly rebuilt
    placeholder canvas and fmt selects the format. Returns None, writes a file at
    1,200 DPI (PNG is 13,200 by 10,200), and measures the real saving renderer.
    Off-page legends, clipped PNG edge pixels and preview drift fail assertions.
    """
    fig = app.Figure(figsize=(11, 8.5), dpi=75)
    if not headless:
        app.FigureCanvasAgg(fig)
    else:
        assert not hasattr(fig.canvas, "get_renderer")
    top, bottom = fig.subplots(2)
    third = bottom.twinx()
    fig.subplots_adjust(left=0.08, right=0.88, top=0.9, bottom=0.184)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_layout_mode = "export"
    fig._gl260_timeline_preview_layout = True
    top._gl260_axis_role = "primary"
    bottom._gl260_axis_role = "right"
    third._gl260_axis_role = "third"
    top.plot([1, 7], [78, 0], label="NaOH (%)")
    top.legend()
    bottom.set_xlabel("Cycle", fontsize=11)
    for label in (
        "Equilibrium pH\n(Guidance)",
        "Calculated pH\n(model)",
        "Reference pH (cycle)",
        "Reference pH (CO2\naligned)",
    ):
        bottom.plot([1, 7], [16, 11], label=label)
    third.plot([1, 7], [136, 20], label="Planning cycle CO2\n(g)")
    third.bar([1, 7], [132, 19], label="Actual cycle CO2 (g)", alpha=0.35)
    # Consolidate both lower axes to match the real six-entry twin-axis legend.
    handles, labels = [], []
    for axis in (bottom, third):
        axis_handles, axis_labels = axis.get_legend_handles_labels()
        handles.extend(axis_handles)
        labels.extend(axis_labels)
    legend = third.legend(
        handles, labels, ncol=6, loc="upper center", borderaxespad=0, fontsize=8
    )
    legend._cycle_timeline_legend_role = "bottom"
    legend._cycle_timeline_bottom_center_below_xlabel = True
    app.UnifiedApp._position_cycle_timeline_centered_bottom_legend(
        None,
        fig=fig,
        host_axis=third,
        legend=legend,
    )
    canvas = fig.canvas
    assert callable(getattr(canvas, "get_renderer", None))
    saved_bounds = []

    def capture(event):
        """Record legend/page pixel bounds from a Matplotlib DrawEvent.

        Takes the saving draw event and returns None; appends local measurements
        without changing layout. Renderer failures propagate to expose bad saves.
        """
        if event.canvas.is_saving():
            bbox = legend.get_window_extent(event.renderer)
            saved_bounds.append((bbox.bounds, fig.bbox.bounds, fig.dpi))

    canvas.mpl_connect("draw_event", capture)
    errors = []
    path = tmp_path / f"timeline-1200.{fmt}"
    host = SimpleNamespace(
        _current_solubility_workflow=lambda: "Analysis",
        _cycle_timeline_preview_fig=None if headless else fig,
        _cycle_timeline_preview_window=None
        if headless
        else SimpleNamespace(winfo_exists=lambda: True),
        _trace_settings_store_for_plot_id=lambda key: {},
        _normalize_plot_refresh_signature_value=lambda value: (),
        _build_cycle_timeline_presentation_figure=lambda workflow: fig,
        _get_export_dpi=lambda: 1200,
        _show_operation_splash=lambda *a, **kw: None,
        _update_operation_splash=lambda *a, **kw: None,
        _hide_operation_splash=lambda *a, **kw: None,
    )
    fig._gl260_cycle_timeline_workflow_key = "Analysis"
    fig._gl260_cycle_timeline_trace_signature = ()
    host._resolve_cycle_timeline_export_plot_figure = (
        app.UnifiedApp._resolve_cycle_timeline_export_plot_figure.__get__(host)
    )
    host._prepare_cycle_timeline_export_figure_for_save = (
        app.UnifiedApp._prepare_cycle_timeline_export_figure_for_save.__get__(host)
    )
    monkeypatch.setattr(app.filedialog, "asksaveasfilename", lambda **kw: str(path))
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *a: None)
    monkeypatch.setattr(app.messagebox, "showerror", lambda *a: errors.append(a))
    before = [axis.get_position().bounds for axis in fig.axes]
    app.UnifiedApp._export_cycle_timeline_plot(host)
    assert not errors, errors
    assert saved_bounds
    for (x, y, w, h), (_, _, page_w, page_h), dpi in saved_bounds:
        assert dpi == (1200 if fmt == "png" else 72)
        assert x >= 0 and y >= 0 and x + w <= page_w and y + h <= page_h, saved_bounds
    assert [axis.get_position().bounds for axis in fig.axes] == before
    assert fig.dpi == 75 and fig.canvas is canvas
    assert path.stat().st_size > 1000
    # Release the high-DPI renderer before decoding the saved PNG for pixel checks.
    canvas.draw()
    if fmt == "png":
        with Image.open(path) as exported:
            assert exported.size == (13200, 10200)
            edge = exported.crop((0, 10192, 13200, 10200)).convert("RGB")
            assert edge.getextrema() == ((255, 255),) * 3
    print("saved output", path, "render bounds", saved_bounds)
