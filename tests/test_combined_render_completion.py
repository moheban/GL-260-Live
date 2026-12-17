"""Check that Combined measurement and audit work cannot stall presentation."""

import time
from types import SimpleNamespace

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_completed_figure_observers_preserve_paint(app):
    """Read actual tick/text state without invalidating completed Agg pixels.

    Takes the isolated app fixture and returns None. Creates a transient figure;
    assertion failures expose stale-state changes that would block splash reveal.
    """
    fig = app.Figure(figsize=(10, 6))
    app.FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    artist = ax.text(0.5, 0.5, "Saved label", clip_on=False)
    fig._gl260_annotation_artist_map = {"label": [artist]}
    elements = [{"id": "label", "type": "text", "visible": True}]
    try:
        app.UnifiedApp._arm_combined_text_visibility_audit(
            SimpleNamespace(), fig, {"primary": ax}, elements
        )
        fig.canvas.draw()
        assert not fig.stale
        assert fig._gl260_combined_text_visibility_issues == ()
        assert fig._gl260_text_visibility_audit_cid is None
        signature = app._combined_final_layout_geometry_signature(fig, ax)
        assert not fig.stale
        assert signature == app._combined_final_layout_geometry_signature(fig, ax)
        assert not fig.stale
        for observer in (
            app.UnifiedApp._overlay_layout_decision_signature,
            app.UnifiedApp._combined_rendered_geometry_signature,
        ):
            assert observer(SimpleNamespace(), fig) is not None
            assert not fig.stale
    finally:
        app.plt.close(fig)


def test_combined_install_paints_after_elements(app, monkeypatch):
    """Exercise deferred finalization and reveal on real TkAgg with saved text.

    Takes isolated app/monkeypatch fixtures; returns None. Creates and destroys a
    private Tk window, canvas and overlay. A profile measurement draw is simulated;
    real legend completion, debug geometry, audit, backend draw and reveal polling run.
    Assertions expose reentrancy, stage reversal or a single-pass completion stall.
    """
    root = app.tk.Tk()
    root.geometry("1000x650+0+0")
    frame = app.ttk.Frame(root)
    frame.pack(fill="both", expand=True)
    fig = app.Figure(figsize=(10, 6))
    ax = fig.add_subplot()
    ax.plot(app.np.linspace(0, 1, 50000), app.np.linspace(0, 1, 50000), label="Trace")
    legend = ax.legend()
    legend._combined_cycle_legend = True
    ax._gl260_axis_role = "primary"
    canvas = app.FigureCanvasTkAgg(fig, master=frame)
    canvas._plot_frame = frame
    canvas.get_tk_widget().pack(fill="both", expand=True)
    root.update()
    frame._plot_key = "fig_combined"
    frame._plot_id = "fig_combined_triple_axis"
    frame._combined_real_figure_installed = True
    frame._post_first_draw_refresh_hold_overlay = True
    frame._plot_initial_render_complete = True
    frame._plot_auto_refresh_state = "done"
    frame._plot_loading_overlay = app.ttk.Frame(frame)
    frame._plot_loading_overlay.place(relwidth=1, relheight=1)
    frame._plot_loading_started_at = time.monotonic()
    stages, callbacks = [], []

    def apply_settings(target, _plot_id, target_canvas):
        """Simulate profile measurement then install text and the real audit.

        Inputs are the active figure/id/canvas; returns None. Draws before text
        installation, as the production profile solver does; errors propagate.
        """
        target_canvas.draw()
        artist = ax.text(0.5, 0.5, "Saved text", clip_on=False)
        target._gl260_annotation_artist_map = {"text": [artist]}
        app.UnifiedApp._arm_combined_text_visibility_audit(
            SimpleNamespace(),
            target,
            {"primary": ax},
            [{"id": "text", "type": "text"}],
        )

    def record_stage(_frame, **kwargs):
        """Record progress messages without dispatching Tk events; return None."""
        stages.append(kwargs.get("message"))

    def loading_cursor(callback, **_kwargs):
        """Queue the captured finalizer on Tk idle; return None or raise TclError."""
        root.after_idle(callback)

    harness = SimpleNamespace(
        _capture_plot_element_placement_state=lambda _plot_id: None,
        _apply_display_settings_for_plot=apply_settings,
        _apply_combined_saved_legend_anchors=lambda _fig: None,
        _collect_combined_legends=lambda _fig: [legend],
        _combined_cycle_legend_capture_enabled=lambda: False,
        _combined_requires_post_first_draw_refresh=lambda: False,
        _combined_overlay_default_target_refreshes=lambda: 1,
        _dbg=lambda *_args: None,
        _is_debug_category_enabled=lambda _category: True,
        _get_combined_cycle_legend=lambda _fig: legend,
        _legend_texts=lambda _legend: ["Trace"],
        _resolve_plot_element_axes=lambda _fig: {"primary": ax},
        _update_plot_loading_overlay_progress=record_stage,
        _with_loading_cursor=loading_cursor,
        _find_plot_tab_canvas=lambda _key: (frame, canvas),
        _log_plot_tab_debug=lambda _message: None,
        _stop_plot_loading_overlay_heartbeat=lambda _frame: None,
    )
    harness._clear_plot_loading_overlay = (
        app.UnifiedApp._clear_plot_loading_overlay.__get__(harness)
    )
    harness._schedule_combined_painted_reveal = (
        app.UnifiedApp._schedule_combined_painted_reveal.__get__(harness)
    )
    harness._register_combined_legend_tracking = (
        app.UnifiedApp._register_combined_legend_tracking.__get__(harness)
    )
    harness._debug_dump_cycle_legend = app.UnifiedApp._debug_dump_cycle_legend.__get__(
        harness
    )
    canvas.mpl_connect("draw_event", lambda _event: callbacks.append(tuple(stages)))
    try:
        started = time.perf_counter()
        app.UnifiedApp._finalize_combined_plot_display(harness, frame, canvas)
        deadline = time.monotonic() + 5
        while frame._plot_loading_overlay is not None and time.monotonic() < deadline:
            root.update()
        assert frame._plot_loading_overlay is None
        assert not frame._post_first_draw_refresh_hold_overlay
        assert frame._plot_auto_refresh_state == "done"
        assert not fig.stale
        assert canvas._gl260_painted_figure is fig
        assert len(callbacks) == 1, callbacks
        assert callbacks[0][-1] == "Final Layout Adjustments..."
        assert stages.index("Adding Plot Elements") < stages.index(
            "Dotting i's and crossing t's..."
        )
        print(f"Combined install-to-reveal: {time.perf_counter() - started:.3f}s")
    finally:
        root.destroy()
        app.plt.close(fig)


def test_combined_finalizer_uses_one_layout_authority(app, monkeypatch):
    """Keep cached Combined verification from repeating a generic layout solve.

    Takes isolated fixtures; returns None. Records solver/verifier calls and
    checks a real figure's final draw. Only transient figure state is mutated;
    assertion failures expose redundant work or missing final verification.
    """
    fig = app.Figure(figsize=(10, 6))
    canvas = app.FigureCanvasAgg(fig)
    fig.add_subplot().plot([0, 1], [0, 1])
    fig._gl260_plot_id = "fig_combined_triple_axis"
    calls = []
    fig._gl260_layout_manager = SimpleNamespace(solve=lambda: calls.append("solve"))
    monkeypatch.setattr(
        app, "_verify_combined_final_canvas_layout", lambda _fig: calls.append("verify")
    )
    try:
        app.UnifiedApp._finalize_matplotlib_canvas_layout(
            SimpleNamespace(),
            canvas=canvas,
            fig=fig,
            keep_export_size=True,
            trigger_resize_event=False,
            force_draw=True,
        )
        assert calls == ["verify"]
        assert not fig.stale
    finally:
        app.plt.close(fig)
