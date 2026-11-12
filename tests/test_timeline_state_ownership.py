"""Exercise timeline ownership with real figures, callbacks and file writes."""

import ast
import os
import textwrap
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent

pytest_plugins = ("test_reaction_endpoint_calibration",)


def timeline(app, size=(8, 5)):
    """Create a transient two-panel Figure with role-tagged legends.

    app supplies Matplotlib; size is inches. Returns a Figure with an Agg canvas
    and two labeled legends. Only local artists are mutated; errors propagate.
    """
    fig = app.Figure(figsize=size)
    app.FigureCanvasAgg(fig)
    for axis, role in zip(fig.subplots(2), ("top", "bottom"), strict=True):
        axis.plot([1, 2], [2, 3], label=role)
        legend = axis.legend(loc=(0.2, 0.3))
        legend._cycle_timeline_legend_role = role
    return fig


def host_for(app, figures):
    """Bind production synchronization methods to three isolated figures.

    app is the application module; figures are embedded/tab/preview Figures.
    Returns a namespace without Tk or persistence writes. Exceptions propagate.
    """
    embedded, detached, preview = figures
    host = SimpleNamespace(
        _sol_cycle_spec_fig=embedded,
        _cycle_timeline_preview_fig=preview,
        _find_plot_tab_canvas=lambda key: (None, detached.canvas),
        _plot_annotation_controllers={},
        _set_plot_dirty_flags=lambda *args, **kw: None,
    )
    for name in (
        "_mirror_cycle_timeline_elements",
        "_mirror_cycle_timeline_legends",
        "_transfer_plot_legend_positions",
        "_capture_cycle_timeline_legend_locs_from_fig",
        "_capture_cycle_timeline_legend_loc_from_fig",
        "_get_cycle_timeline_main_legend",
        "_mark_plot_elements_dirty",
        "_register_cycle_timeline_embedded_legend_sync",
        "_register_cycle_timeline_generated_tab_legend_tracking",
        "_teardown_cycle_timeline_generated_tab_legend_tracking",
        "_register_cycle_timeline_preview_legend_tracking",
        "_teardown_cycle_timeline_preview_legend_tracking",
    ):
        setattr(host, name, getattr(app.UnifiedApp, name).__get__(host))
    return host


def corners(fig):
    """Measure both legend lower-left corners in axes coordinates.

    fig is a transient Figure. Returns a two-by-two array after drawing its
    canvas; no persistent state changes occur and drawing errors propagate.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    return np.array(
        [
            axis.transAxes.inverted().transform(
                axis.get_legend().get_window_extent(renderer).p0
            )
            for axis in fig.axes
        ]
    )


@pytest.mark.parametrize("source_index", [0, 1, 2])
def test_completed_legend_drag_mirrors_all_surfaces(app, source_index):
    """Dispatch real drag callbacks on embedded, detached and preview canvases.

    Fixtures and integer source_index select isolated source artists. Returns
    None, mutates local figures, and raises if either legend fails to propagate.
    """
    figures = [timeline(app, size) for size in ((8, 5), (10, 6), (11, 8.5))]
    host = host_for(app, figures)
    source = figures[source_index]
    if source_index == 0:
        host._register_cycle_timeline_embedded_legend_sync(source, source.canvas)
    else:
        register = (
            host._register_cycle_timeline_generated_tab_legend_tracking
            if source_index == 1
            else host._register_cycle_timeline_preview_legend_tracking
        )
        register(source, canvas=source.canvas)
        prefix = (
            "_cycle_timeline_generated_tab"
            if source_index == 1
            else "_cycle_timeline_preview"
        )
        setattr(host, prefix + "_legend_drag_active", True)
        setattr(host, prefix + "_legend_drag_moved", True)
    source.axes[0].get_legend().set_loc((0.42, 0.51))
    source.axes[1].get_legend().set_loc((0.61, 0.12))
    source.canvas.callbacks.process(
        "button_release_event",
        MouseEvent("button_release_event", source.canvas, 1, 1),
    )
    for fig in figures:
        np.testing.assert_allclose(corners(fig), corners(source), atol=1e-10)


def test_elements_notify_mirrors_without_controller_retarget(app, monkeypatch):
    """Exercise real element edits, undo and deletion across three canvases.

    Fixtures isolate the shared settings store. Returns None and verifies text
    artists plus the active controller target after completed editing callbacks.
    Only transient artists/settings change; assertion failures propagate.
    """
    figures = [timeline(app) for _ in range(3)]
    host = host_for(app, figures)
    settings = {}
    monkeypatch.setattr(app, "settings", settings)
    store = app.AnnotationStore(settings)
    store.set_elements(
        "fig_cycle_timeline",
        [
            {
                "id": "note",
                "type": "text",
                "coord_space": "data",
                "geometry": {"x": 1.3, "y": 2.4, "text": "Shared note"},
            }
        ],
    )
    host._annotation_renderer = app.AnnotationRenderer()
    host._resolve_plot_element_axes = lambda fig: {"primary": fig.axes[0]}
    host._clear_plot_element_artists = (
        app.UnifiedApp._clear_plot_element_artists.__get__(host)
    )
    host._apply_plot_elements = app.UnifiedApp._apply_plot_elements.__get__(host)
    controller = app.PlotAnnotationsController(
        "fig_cycle_timeline",
        figures[1],
        figures[1].canvas,
        store,
        host._annotation_renderer,
        {"primary": figures[1].axes[0]},
        {},
        on_elements_changed=host._mark_plot_elements_dirty,
    )
    host._plot_annotation_controllers["fig_cycle_timeline"] = controller
    controller.update_element_properties("note", geometry_updates={"x": 1.65})
    for fig in figures:
        text = next(
            text for text in fig.axes[0].texts if text.get_text() == "Shared note"
        )
        assert text.get_position() == (1.65, 2.4)
    controller.undo()
    for fig in figures:
        text = next(
            text for text in fig.axes[0].texts if text.get_text() == "Shared note"
        )
        assert text.get_position() == (1.3, 2.4)
    controller._selected_id = "note"
    controller.delete_selected()
    assert all(
        not any(text.get_text() == "Shared note" for text in fig.axes[0].texts)
        for fig in figures
    )
    assert controller._fig is figures[1]
    assert not host._cycle_timeline_mirroring_elements
    # Behavior-only elements must update the editor's traces as well as mirrors.
    for fig in figures:
        fig.axes[0].lines[0]._gl260_series_key = "y2"
    store.set_elements(
        "fig_cycle_timeline",
        [
            {
                "id": "start",
                "type": "trace_start",
                "geometry": {"x_start": 1.5, "trace_key": "y2"},
            }
        ],
    )
    controller._commit_history()
    for fig in figures:
        values = fig.axes[0].lines[0].get_ydata()
        assert np.isnan(values[0]) and values[1] == 3
    controller.disconnect()


def test_preview_install_does_not_resolve_layout_again(app):
    """Run the production preview-install finalization call with layout observers.

    app provides the real finalizer and preview function source. Returns None;
    draws a transient Agg canvas and verifies installation adds no second layout
    solve after the shared presentation build. Syntax or geometry errors raise.
    """
    fig = timeline(app, (11, 8.5))
    fig._gl260_plot_id = "fig_cycle_timeline"
    calls = []
    fig._gl260_layout_manager = SimpleNamespace(
        solve=lambda **kw: calls.append("solve")
    )
    host = SimpleNamespace(
        _run_cycle_timeline_layout_manager_verification=lambda *args, **kw: (
            calls.append("verify")
        ),
        _get_cycle_plot_prefs=lambda: {},
    )
    host._finalize_matplotlib_canvas_layout = (
        app.UnifiedApp._finalize_matplotlib_canvas_layout.__get__(host)
    )
    source = Path(app.__file__).read_text(encoding="utf-8-sig")
    start = source.index("\n    def _open_cycle_timeline_plot_preview(") + 1
    end = source.index("\n    def ", start + 1)
    tree = ast.parse(textwrap.dedent(source[start:end]))
    call = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "_finalize_matplotlib_canvas_layout"
    )
    positions = [axis.get_position().bounds for axis in fig.axes]
    eval(
        compile(ast.Expression(call), "preview-install", "eval"),
        {
            "self": host,
            "fig": fig,
            "canvas": fig.canvas,
            "widget": object(),
        },
    )
    assert not calls
    np.testing.assert_allclose(
        [axis.get_position().bounds for axis in fig.axes], positions
    )


@pytest.mark.parametrize("fmt", ["png", "pdf", "svg"])
def test_closed_preview_export_uses_canonical_presentation(
    app, monkeypatch, tmp_path, fmt
):
    """Check shared preview/export construction ignores a stale detached tab.

    Fixtures isolate files/dialogs; fmt selects a real output format. Returns
    None; writes a file and compares preview geometry with post-close export.
    Build-policy, state ownership and save failures propagate as assertions.
    """
    figures = [timeline(app) for _ in range(3)]
    host = host_for(app, figures)
    host._cycle_timeline_preview_fig = None
    figures[0].axes[0].get_legend().set_loc((0.4, 0.55))
    figures[1].axes[0].get_legend().set_loc((0.8, 0.1))
    calls = []

    def build(size, **kw):
        """Record requested build policy and return a fresh transient figure.

        size is inches; keyword options select production layout policy. Returns
        a Figure, appends local call metadata, and propagates render errors.
        """
        calls.append(kw)
        return timeline(app, size)

    host._build_cycle_timeline_export_figure = build
    host._apply_gl260_legend_sizing = lambda *args, **kw: None
    host._reposition_cycle_timeline_centered_bottom_legends = lambda fig: None
    host._build_cycle_timeline_presentation_figure = (
        app.UnifiedApp._build_cycle_timeline_presentation_figure.__get__(host)
    )
    host._resolve_cycle_timeline_export_plot_figure = (
        app.UnifiedApp._resolve_cycle_timeline_export_plot_figure.__get__(host)
    )
    host._current_solubility_workflow = lambda: "Analysis"
    host._trace_settings_store_for_plot_id = lambda key: {}
    host._normalize_plot_refresh_signature_value = lambda value: ()
    host._get_export_dpi = lambda: 100
    host._show_operation_splash = lambda *args, **kw: None
    host._update_operation_splash = lambda **kw: None
    host._hide_operation_splash = lambda **kw: None
    host._prepare_cycle_timeline_export_figure_for_save = (
        app.UnifiedApp._prepare_cycle_timeline_export_figure_for_save.__get__(host)
    )
    preview = host._build_cycle_timeline_presentation_figure("Analysis")
    expected = corners(preview)
    saved = []
    original_save = app.Figure.savefig

    def save(fig, *args, **kw):
        """Observe geometry while writing the requested file with Matplotlib.

        Arguments mirror savefig. Returns its result; records local geometry and
        writes the file. Save failures propagate through the exporter dialog.
        """
        saved.append(corners(fig))
        return original_save(fig, *args, **kw)

    errors = []
    path = tmp_path / f"timeline.{fmt}"
    monkeypatch.setattr(app.Figure, "savefig", save)
    monkeypatch.setattr(app.filedialog, "asksaveasfilename", lambda **kw: str(path))
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *args: None)
    monkeypatch.setattr(app.messagebox, "showerror", lambda *args: errors.append(args))
    app.UnifiedApp._export_cycle_timeline_plot(host)
    assert not errors, errors
    assert path.stat().st_size > 100
    assert len(calls) == 2 and all(call["preview_interactive_legend"] for call in calls)
    np.testing.assert_allclose(saved[0], expected, atol=1e-10)
    np.testing.assert_allclose(expected, corners(figures[0]), atol=1e-10)
    # Exercise the actual tab writer as well: its final placement transfer used
    # to overwrite the resolved export with stale detached-tab geometry.
    source = Path(app.__file__).read_text(encoding="utf-8-sig")
    start = source.index("        def _save_selected_formats():")
    end = source.index("        # Closure captures _add_plot_tab state", start + 10)
    host._compute_output_dimensions = lambda *args: (11, 8.5)
    host._is_advanced_plot_tab = lambda frame: False
    host._resolve_generated_profile_export_figure = (
        app.UnifiedApp._resolve_generated_profile_export_figure.__get__(host)
    )
    namespace = dict(
        self=host,
        fig=figures[1],
        canvas=figures[1].canvas,
        frame=object(),
        plot_key="fig_cycle_timeline_tab",
        plot_id="fig_cycle_timeline",
        title="Cycle Speciation Timeline",
        plot_profile={},
        _persist_plot_export_formats=lambda: None,
        _selected_formats=lambda: [fmt],
        format_specs={fmt: (fmt.upper(), f"*.{fmt}")},
        filedialog=SimpleNamespace(asksaveasfilename=lambda **kw: str(path)),
        messagebox=SimpleNamespace(showerror=lambda *args: errors.append(args)),
        _sanitize_figure_text_artists=lambda fig: None,
        Mapping=Mapping,
        os=os,
    )
    exec(compile(textwrap.dedent(source[start:end]), app.__file__, "exec"), namespace)
    namespace["_save_selected_formats"]()
    assert not errors, errors
    assert len(saved) == 2
    np.testing.assert_allclose(saved[1], expected, atol=1e-10)
