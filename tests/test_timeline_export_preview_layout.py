"""Check timeline export preserves the authoritative preview geometry."""

from types import SimpleNamespace

import numpy as np
import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("fmt", ["png", "pdf", "svg"])
def test_live_preview_export_geometry(app, monkeypatch, tmp_path, fmt):
    """Save a manually arranged preview through the actual timeline exporter.

    Fixtures isolate dialogs, settings, and output files; fmt selects the format.
    Returns None, writes one file, and asserts canvas/axes/legend/text stability.
    Export or geometry failures propagate through the captured error dialog.
    """
    fig = app.Figure(figsize=(11, 8.5))
    canvas = app.FigureCanvasAgg(fig)
    top, bottom = fig.subplots(2)
    for axis in (top, bottom):
        axis.plot([1, 2], [1, 2], label="Trace")
        axis.legend(loc=(0.31, 0.24))
    note = bottom.annotate("Manual note", (0.6, 0.4), xycoords="axes fraction")
    fig.subplots_adjust(left=0.12, bottom=0.14, hspace=0.4)
    fig._gl260_cycle_timeline_workflow_key = "Analysis"
    fig._gl260_cycle_timeline_trace_signature = ()
    errors = []
    host = SimpleNamespace(
        _cycle_timeline_preview_fig=fig,
        _cycle_timeline_preview_window=SimpleNamespace(winfo_exists=lambda: True),
        _current_solubility_workflow=lambda: "Analysis",
        _trace_settings_store_for_plot_id=lambda key: {},
        _normalize_plot_refresh_signature_value=lambda value: (),
        _get_export_dpi=lambda: 200,
        _show_operation_splash=lambda *args, **kw: None,
        _update_operation_splash=lambda **kw: None,
        _hide_operation_splash=lambda **kw: None,
    )
    host._resolve_cycle_timeline_export_plot_figure = (
        app.UnifiedApp._resolve_cycle_timeline_export_plot_figure.__get__(host)
    )
    # Exercise the shared preparation boundary as well as the dedicated exporter.
    prepare = app.UnifiedApp._prepare_cycle_timeline_export_figure_for_save
    assert prepare(host, fig) is fig
    host._prepare_cycle_timeline_export_figure_for_save = prepare.__get__(host)
    path = tmp_path / f"timeline.{fmt}"
    monkeypatch.setattr(app.filedialog, "asksaveasfilename", lambda **kw: str(path))
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *args: None)
    monkeypatch.setattr(app.messagebox, "showerror", lambda *args: errors.append(args))
    canvas.draw()
    positions = [axis.get_position().bounds for axis in fig.axes]
    legends = [axis.get_legend()._loc for axis in fig.axes]
    app.UnifiedApp._export_cycle_timeline_plot(host)
    assert not errors, errors
    assert path.stat().st_size > 100
    assert fig.canvas is canvas
    np.testing.assert_allclose(
        [axis.get_position().bounds for axis in fig.axes], positions
    )
    assert [axis.get_legend()._loc for axis in fig.axes] == legends
    assert note.get_position() == (0.6, 0.4)


@pytest.mark.parametrize(
    "name",
    [
        "_regression_test_generated_timeline_save_as_prefers_open_preview_source",
        "_regression_test_generated_timeline_save_as_rebuild_prepare_once_skips_generic_postprocess",
    ],
)
def test_generated_timeline_source_policy(app, name):
    """Run existing live-preview and rebuilt-export routing checks by name.

    The app fixture isolates settings; returns None, creates transient figures,
    and propagates production harness assertions on source/preparation policy.
    """
    getattr(app, name)()
