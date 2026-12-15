"""Verify committed Combined preview geometry repaints on close without clicks."""

import copy
from types import MethodType, SimpleNamespace

import numpy as np
import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.fixture(scope="module")
def tk_root(app):
    """Share one Tk interpreter while each check owns separate toplevel windows.

    Takes the isolated app fixture; yields a hidden Tk root. Avoids repeated Tcl
    initialization in one process, which this Windows environment intermittently
    rejects. The interpreter is destroyed after all focused checks, including
    assertion failures; individual tests release their own figures and windows.
    """
    root = app.tk.Tk()
    root.withdraw()
    try:
        yield root
    finally:
        root.destroy()


@pytest.mark.parametrize("handle", ["move", "tail", "head"])
def test_arrow_preview_close_repaints_saved_endpoints(
    app, monkeypatch, tk_root, handle
):
    """Drag an arrow on real TkAgg and close through the production sync path.

    Uses isolated app/monkeypatch fixtures and a drag-handle name; returns None.
    Creates private Tk windows, figures and a shared annotation store. Exercises
    controller drag/release, preview dirty notification, close gating, display
    re-render and export-sized rendering. Settings writes are captured in memory;
    windows/controllers are cleaned up even on assertion or toolkit failures.
    """
    plot_id = "fig_combined_triple_axis"
    isolated = {
        "plot_elements": {
            plot_id: [
                {
                    "id": "arrow-test",
                    "type": "arrow",
                    "axes_target": "primary",
                    "coord_space": "data",
                    "visible": True,
                    "locked": False,
                    "geometry": {"x0": 2.0, "y0": 3.0, "x1": 5.0, "y1": 6.0},
                    "style": {"color": "black"},
                }
            ]
        }
    }
    saved = []
    monkeypatch.setattr(app, "settings", isolated)
    monkeypatch.setattr(
        app, "_save_settings_to_disk", lambda: saved.append(copy.deepcopy(isolated))
    )
    store = app.AnnotationStore(isolated)
    renderer = app.AnnotationRenderer()
    root = app.tk.Toplevel(tk_root)
    root.geometry("800x500+10+10")
    preview = app.tk.Toplevel(root)
    preview.geometry("900x600+30+30")
    figures, controllers = [], []
    try:
        for window in (root, preview):
            fig = app.Figure(figsize=(8, 5))
            ax = fig.add_subplot()
            ax.set(xlim=(0, 10), ylim=(0, 10))
            canvas = app.FigureCanvasTkAgg(fig, master=window)
            canvas.get_tk_widget().pack(fill="both", expand=True)
            figures.append(fig)
            controllers.append(
                app.PlotAnnotationsController(
                    plot_id,
                    fig,
                    canvas,
                    store,
                    renderer,
                    {"primary": ax},
                    {"primary": "Primary"},
                )
            )
        root.update()
        display_fig, preview_fig = figures
        display_controller, preview_controller = controllers
        frame = SimpleNamespace(_plot_key="fig_combined", _plot_id=plot_id)
        dirty = []
        host = SimpleNamespace(
            _combined_plot_preview_window=preview,
            _combined_plot_preview_fig=preview_fig,
            _combined_plot_preview_annotation_controller=preview_controller,
            _combined_plot_preview_plot_id=plot_id,
            _combined_plot_preview_elements_changed=False,
            _combined_plot_preview_request_token=0,
            _plot_tabs=[frame],
            _plot_element_windows={},
            _plot_annotation_panels={},
            _plot_annotation_controllers={plot_id: display_controller},
            _find_plot_tab_canvas=lambda _key: (frame, display_fig.canvas),
            _resolve_plot_element_axes=lambda fig: {"primary": fig.axes[0]},
            _plot_element_axis_labels=lambda _fig: {"primary": "Primary"},
            _set_plot_dirty_flags=lambda *args, **kwargs: dirty.append((args, kwargs)),
            _stop_combined_plot_preview_timer=lambda: None,
            _capture_combined_legend_anchor_from_fig=lambda *args, **kwargs: None,
            _apply_saved_cycle_legend_state_to_display_combined=lambda: None,
        )
        for name in (
            "_on_combined_plot_preview_elements_changed",
            "_mark_plot_elements_dirty",
            "_close_preview_elements_editor",
            "_teardown_combined_plot_preview_annotation_controller",
            "_sync_combined_plot_preview_elements_to_display",
            "_close_combined_plot_preview_window",
        ):
            setattr(host, name, MethodType(getattr(app.UnifiedApp, name), host))
        preview_controller._on_elements_changed = (
            host._on_combined_plot_preview_elements_changed
        )
        element = store.elements_for(plot_id)[0]
        original = copy.deepcopy(element["geometry"])
        initial_pixels = np.asarray(display_fig.canvas.buffer_rgba()).copy()
        axis = preview_fig.axes[0]
        start = (2.0, 3.0) if handle != "head" else (5.0, 6.0)
        finish = (start[0] + 1.0, start[1] + 0.5)

        def event_at(point):
            """Convert a data-coordinate pair into a synthetic pointer event.

            Returns a namespace in the real preview axis with pixel/data values;
            reads transforms only and lets transform failures propagate.
            """
            x, y = axis.transData.transform(point)
            return SimpleNamespace(
                x=x, y=y, xdata=point[0], ydata=point[1], inaxes=axis
            )

        preview_controller._start_drag(element, handle, event_at(start), axis)
        preview_controller._on_motion(event_at(finish))
        preview_controller._on_release(event_at(finish))
        expected = copy.deepcopy(element["geometry"])
        assert expected != original
        assert saved[-1]["plot_elements"][plot_id][0]["geometry"] == expected
        # Persistence alone must not be mistaken for a completed display update.
        old_artist = display_fig._gl260_annotation_artist_map["arrow-test"][0]
        np.testing.assert_allclose(old_artist.xy, (original["x1"], original["y1"]))
        assert host._combined_plot_preview_elements_changed and dirty
        host._close_combined_plot_preview_window()
        root.update()
        artist = display_fig._gl260_annotation_artist_map["arrow-test"][0]
        np.testing.assert_allclose(artist.xy, (expected["x1"], expected["y1"]))
        np.testing.assert_allclose(
            artist.get_position(), (expected["x0"], expected["y0"])
        )
        assert not np.array_equal(
            initial_pixels, np.asarray(display_fig.canvas.buffer_rgba())
        )
        assert not host._combined_plot_preview_elements_changed
        assert host._combined_plot_preview_annotation_controller is None
        np.testing.assert_allclose(display_fig.axes[0].get_xlim(), (0, 10))
        np.testing.assert_allclose(display_fig.axes[0].get_ylim(), (0, 10))
        export = app.Figure(figsize=(11, 8.5), dpi=150)
        figures.append(export)
        app.FigureCanvasAgg(export)
        export_axis = export.add_subplot()
        export_axis.set(xlim=(0, 10), ylim=(0, 10))
        renderer.render(export, {"primary": export_axis}, store.elements_for(plot_id))
        export.canvas.draw()
        restored = export._gl260_annotation_artist_map["arrow-test"][0]
        np.testing.assert_allclose(restored.xy, artist.xy)
        np.testing.assert_allclose(restored.get_position(), artist.get_position())
    finally:
        for controller in controllers:
            controller.disconnect()
        for fig in figures:
            app.plt.close(fig)
        root.destroy()


def test_preview_dirty_notification_survives_optional_tracking_failure(app):
    """Keep close-time sync armed when optional dirty-layer tracking raises.

    Uses the imported app fixture and an isolated host; returns None. Confirms
    empty identifiers do nothing and a failed dirty tracker cannot suppress the
    committed preview edit. No figures, settings writes or UI work are involved.
    """

    def unavailable(_plot_id):
        """Raise a simulated optional tracker failure for a plot identifier."""
        raise RuntimeError("tracker unavailable")

    host = SimpleNamespace(
        _combined_plot_preview_elements_changed=False,
        _mark_plot_elements_dirty=unavailable,
    )
    callback = app.UnifiedApp._on_combined_plot_preview_elements_changed
    callback(host, "")
    assert not host._combined_plot_preview_elements_changed
    callback(host, "fig_combined_triple_axis")
    assert host._combined_plot_preview_elements_changed
    assert host._combined_plot_preview_plot_id == "fig_combined_triple_axis"


def test_operation_splash_settles_controls_before_export_work(app, tk_root):
    """Present actual splash controls between synchronous export stages.

    Uses the isolated app fixture; returns None. Creates a private Tk host with
    production splash methods and exercises render/save/completion updates without
    a mainloop yield. Verifies idle widget painting occurs, queued timers stay
    deferred, the default draw-completion path stays isolated, and heartbeat
    resources are released. Toolkit failures propagate; the root is always freed.
    """

    class Host(app.tk.Toplevel):
        """Host production splash methods without initializing a full workbook."""

    for name in (
        "_show_operation_splash",
        "_update_operation_splash",
        "_hide_operation_splash",
        "_paint_loading_feedback",
        "_resolve_operation_splash_stage_key",
        "_stop_operation_splash_heartbeat",
        "_start_operation_splash_heartbeat",
        "_format_wall_clock_elapsed",
        "_format_loading_stage_label",
        "_resolve_loading_detail_base",
        "_compose_loading_detail_with_elapsed",
        "_format_loading_progress_footer",
    ):
        setattr(Host, name, app.UnifiedApp.__dict__[name])
    root = Host(tk_root)
    events = []
    try:
        root.geometry("800x500+10+10")
        root.update()
        root.after_idle(lambda: events.append("idle"))
        root.after(0, lambda: events.append("timer"))
        root._paint_loading_feedback(root)
        assert events == []
        root._show_operation_splash(
            "Export Combined Triple-Axis Plot", context="combined_plot_export"
        )
        window = root._operation_splash_window
        assert events == ["idle"]
        for message, progress, stage in (
            ("Rendering combined plot for export...", 35, "render"),
            ("Saving PNG export...", 70, "save"),
            ("Saved PNG export.", 94, "save"),
        ):
            root.after_idle(lambda: events.append("stage-painted"))
            before = events.count("stage-painted")
            root._update_operation_splash(
                message=message, progress=progress, stage_key=stage
            )
            assert events.count("stage-painted") == before + 1
            assert "timer" not in events
            assert window.winfo_ismapped()
            assert root._operation_splash_label.winfo_ismapped()
            assert root._operation_splash_label.winfo_width() > 1
            assert root._operation_splash_label.cget("text") == message
            assert root._operation_splash_progress_var.get() == progress
            assert str(progress) in root._operation_splash_progress_label.cget("text")
            container = root._operation_splash_label.master
            bars = [
                child
                for child in container.winfo_children()
                if isinstance(child, app.ttk.Progressbar)
            ]
            assert len(bars) == 1 and bars[0].winfo_ismapped()
            assert bars[0].winfo_width() > 1
        root._update_operation_splash(progress=100, stage_key="ready")
        assert root._operation_splash_heartbeat_after_id is None
        root._hide_operation_splash(context="combined_plot_export")
        assert root._operation_splash_window is None
    finally:
        root.destroy()
