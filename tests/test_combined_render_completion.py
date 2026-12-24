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


def test_combined_geometry_timeout_reaches_fallback_render(app, monkeypatch):
    """Finalize an unmapped canvas after one timeout, then accept live geometry.

    Takes isolated app/monkeypatch fixtures; returns None. Uses real Agg drawing
    with a deterministic Tk callback queue. Checks waiter cleanup, configured
    inches, successful readiness, and failed idle scheduling without touching
    user settings. Assertion failures propagate; transient figures are closed.
    """
    fig = app.Figure(figsize=(10, 6), dpi=100)
    canvas = app.FigureCanvasAgg(fig)
    fig.add_subplot().plot([0, 1], [0, 1])
    size = [1, 1]
    bindings, timers, idle, logs, renders = {}, {}, [], [], []

    def bind(sequence, callback, **kwargs):
        """Register a fake Configure callback and return its unique binding ID."""
        key = str(len(bindings))
        bindings[key] = (sequence, callback)
        return key

    def after(delay, callback):
        """Capture a timeout without sleeping; return its cancellation token."""
        timers["timeout"] = callback
        return "timeout"

    def render(callback, **kwargs):
        """Execute the production render and record its resulting figure size."""
        callback()
        renders.append(tuple(fig.get_size_inches()))

    widget = SimpleNamespace(
        winfo_width=lambda: size[0],
        winfo_height=lambda: size[1],
        bind=bind,
        unbind=lambda sequence, key: bindings.pop(key, None),
    )
    canvas.get_tk_widget = lambda: widget
    frame = SimpleNamespace(
        _plot_initial_render_complete=True,
        _plot_auto_refresh_state="done",
        bind=bind,
        unbind=widget.unbind,
    )
    harness = SimpleNamespace(
        after=after,
        after_idle=idle.append,
        after_cancel=lambda key: timers.pop(key, None),
        _log_plot_tab_debug=logs.append,
        _compute_target_figsize_inches=lambda: (11.0, 8.5),
        _apply_combined_saved_legend_anchors=lambda figure: None,
        _register_combined_legend_tracking=lambda *args, **kwargs: None,
        _update_plot_loading_overlay_progress=lambda *args, **kwargs: None,
        _with_loading_cursor=render,
    )
    harness._finalize_combined_plot_display = (
        app.UnifiedApp._finalize_combined_plot_display.__get__(harness)
    )
    monkeypatch.setattr(app, "_sync_combined_display_dpi", lambda *args: None)
    monkeypatch.setattr(app, "_verify_combined_final_canvas_layout", lambda *args: None)
    try:
        harness._finalize_combined_plot_display(frame, canvas)
        assert len(timers) == 1 and not renders
        stale_signal = next(
            callback
            for sequence, callback in bindings.values()
            if sequence == "<Configure>"
        )
        timers["timeout"]()
        while idle:
            idle.pop(0)()
        assert renders == [(11.0, 8.5)]
        assert len(logs) == 1
        assert not timers and not bindings
        assert frame._combined_finalize_geometry_wait is None
        assert not frame._combined_display_finalizing
        stale_signal()
        assert not idle and len(renders) == 1

        # A later display transaction still waits and uses actual widget pixels.
        harness._finalize_combined_plot_display(frame, canvas)
        size[:] = [800, 600]
        next(
            callback
            for sequence, callback in bindings.values()
            if sequence == "<Configure>"
        )()
        while idle:
            idle.pop(0)()
        assert renders[-1] == (8.0, 6.0)
        assert len(renders) == 2 and len(logs) == 1
        assert not timers and not bindings

        def fail_idle(callback):
            """Simulate Tk scheduling failure so the direct resume path is tested."""
            raise RuntimeError("idle scheduling unavailable")

        size[:] = [1, 1]
        harness.after_idle = fail_idle
        harness._finalize_combined_plot_display(frame, canvas)
        timers["timeout"]()
        assert renders[-1] == (11.0, 8.5)
        assert len(renders) == 3 and len(logs) == 2
        assert not timers and not bindings

        # A close cancels the owned timeout and invalidates callbacks already queued.
        harness.after_idle = idle.append
        harness._finalize_combined_plot_display(frame, canvas)
        queued_timeout = timers["timeout"]
        destroy = next(
            callback
            for sequence, callback in bindings.values()
            if sequence == "<Destroy>"
        )
        destroy(SimpleNamespace(widget=widget))
        widget.winfo_exists = lambda: False
        queued_timeout()
        while idle:
            idle.pop(0)()
        harness._finalize_combined_plot_display(frame, canvas)
        assert len(renders) == 3 and len(logs) == 2
        assert not timers and not bindings
        assert frame._combined_finalize_geometry_wait is None
    finally:
        app.plt.close(fig)


def test_combined_left_padding_survives_final_layout_and_export(app, tmp_path):
    """Measure exterior label clearance in display and printed PNG geometry.

    Takes the isolated app and temporary output directory; returns None. Runs
    production layout verification with authoritative margins at two DPIs,
    multiline y labels and scientific offset text. Changes padding and reruns
    verification to test cache invalidation. Saves isolated PNG files and closes
    figures; geometry or output failures raise assertion errors.
    """
    from PIL import Image

    for mode, dpi in (("display", 100), ("export", 200)):
        fig = app.Figure(figsize=(8, 6), dpi=dpi)
        app.FigureCanvasAgg(fig)
        axis = fig.add_subplot()
        axis._gl260_axis_role = "primary"
        axis.plot([0, 1], [1e8, 1e8 + 1])
        axis.set_ylabel("Reactor pressure\nMeasured pressure (PSIg)", fontsize=18)
        right = axis.twinx()
        right._gl260_axis_role = "right"
        right.set_ylabel("Temperature")
        third = axis.twinx()
        third._gl260_axis_role = "third"
        third.spines["right"].set_position(("axes", 1.12))
        third.set_ylabel("Derivative")
        fig._gl260_plot_id = "fig_combined_triple_axis"
        fig._gl260_layout_mode = mode
        manager = app.PlotLayoutManager(
            fig,
            mode=mode,
            left_pad_pct=3.0,
            export_pad_pts=9.0,
            margins_authoritative=True,
            baseline_margins={"left": 0.02, "right": 0.78},
        )
        manager.register_axes(axis, right, third)
        fig._gl260_layout_manager = manager
        try:
            for percent in (3.0, 6.0):
                manager.left_pad_pct = percent
                before = app._combined_final_layout_geometry_signature(fig, axis)
                result = app._verify_combined_final_canvas_layout(fig)
                assert not any("failed" in issue for issue in result.get("issues", []))
                fig.canvas.draw()
                renderer = fig.canvas.get_renderer()
                expected = percent / 100.0
                if mode == "export":
                    expected += 9.0 / (8 * 72)
                left = min(
                    item.get_tightbbox(renderer).x0 / fig.bbox.width
                    for item in (axis, right, third)
                )
                assert left >= expected - 1 / fig.bbox.width, (mode, percent, left)
                assert axis.yaxis.label.get_window_extent(renderer).x0 > 0
                after = app._combined_final_layout_geometry_signature(fig, axis)
                assert before != after
                assert fig._gl260_combined_final_layout_signature == after
                if percent == 6.0:
                    output = tmp_path / f"combined-{mode}.png"
                    fig.savefig(output, dpi=dpi)
                    with Image.open(output) as image:
                        assert image.size == (8 * dpi, 6 * dpi)
                baseline = float(fig.subplotpars.left)
                final_result = app._verify_combined_final_canvas_layout(fig, force=True)
                assert "combined_left_whitespace_high" not in final_result.get(
                    "issues", []
                )
                assert abs(float(fig.subplotpars.left) - baseline) < 1 / fig.bbox.width
        finally:
            app.plt.close(fig)


def test_combined_geometry_wait_cancels_on_real_tk_close(app):
    """Destroy a real waiting TkAgg canvas and prove no timeout can resume it.

    Takes the isolated app fixture; returns None. Creates a withdrawn private Tk
    window and captures its scheduled timeout. Destroys the actual plot frame,
    dispatches idle callbacks, then invokes the stale timeout to reproduce the
    close race. Asserts cancellation and no log/render; closes all local widgets
    and figures even on failure. User windows and settings are untouched.
    """
    root = app.tk.Tk()
    root.withdraw()
    frame = app.ttk.Frame(root)
    frame.pack()
    fig = app.Figure()
    canvas = app.FigureCanvasTkAgg(fig, master=frame)
    canvas.get_tk_widget().pack()
    timers, logs, renders = {}, [], []

    def after(delay, callback):
        """Capture a callback under a stable token; return the token without waiting."""
        timers["timeout"] = callback
        return "timeout"

    harness = SimpleNamespace(
        after=after,
        after_idle=root.after_idle,
        after_cancel=lambda key: timers.pop(key, None),
        _log_plot_tab_debug=logs.append,
        _with_loading_cursor=lambda *args, **kwargs: renders.append(args),
    )
    harness._finalize_combined_plot_display = (
        app.UnifiedApp._finalize_combined_plot_display.__get__(harness)
    )
    try:
        harness._finalize_combined_plot_display(frame, canvas)
        assert frame._combined_finalize_geometry_wait["active"]
        queued_timeout = timers["timeout"]
        frame.destroy()
        root.update()
        queued_timeout()
        assert frame._combined_finalize_geometry_wait is None
        assert not timers and not logs and not renders
        harness._finalize_combined_plot_display(frame, canvas)
        assert not timers and not logs and not renders
    finally:
        root.destroy()
        app.plt.close(fig)
