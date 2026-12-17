"""Check Combined callback ownership and annotation placement across y ranges."""

import gc
import time
from copy import deepcopy
from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_measurement_callbacks_keep_live_registry(app, monkeypatch):
    """Exercise callback changes inside nested measurement scopes.

    Uses the app and monkeypatch fixtures; returns None. Creates transient
    callbacks and captures weakref errors. Failures expose lost registrations,
    premature draw delivery, or incorrect dispatch restoration after exceptions.
    """
    fig = app.Figure()
    canvas = app.FigureCanvasAgg(fig)
    registry = canvas.callbacks
    original_storage = registry.callbacks
    deliveries, errors = [], []
    monkeypatch.setattr(app.sys, "unraisablehook", errors.append)

    class Listener:
        """Supply a weakly held callback whose lifetime can end during layout."""

        def pick(self, event):
            """Record the supplied event; return None without other side effects."""
            deliveries.append(event)

    listener = Listener()
    registry.connect("draw_event", lambda event: deliveries.append(event))
    with pytest.raises(RuntimeError, match="measurement"):
        with app._suspend_plot_draw_events(canvas):
            cid = registry.connect("pick_event", listener.pick)
            with app._suspend_plot_draw_events(canvas):
                registry.process("draw_event", "hidden")
                registry.process("pick_event", "picked")
            assert registry.callbacks is original_storage
            registry.disconnect(cid)
            registry.connect("pick_event", listener.pick)
            raise RuntimeError("measurement")
    del listener
    gc.collect()
    registry.process("draw_event", "painted")
    assert deliveries == ["picked", "painted"]
    assert not errors
    assert "process" not in vars(registry)
    assert "pick_event" not in registry.callbacks


@pytest.mark.parametrize("element_type", ["text", "arrow", "callout"])
def test_combined_y_range_preserves_preview_composition(app, element_type):
    """Migrate saved geometry against the old range and render at the new range.

    Takes the app and element type; returns None. Uses real transforms and
    renderer artists on detached figures. Checks time anchors, both arrow
    endpoints, repeat migration and in-place updates; assertion errors propagate.
    """
    old = app.Figure()
    app.FigureCanvasAgg(old)
    before = old.add_subplot()
    before.set_xlim(0, 2)
    before.set_ylim(0, 1600)
    new = app.Figure()
    app.FigureCanvasAgg(new)
    after = new.add_subplot()
    after.set_xlim(0, 2)
    after.set_ylim(0, 1250)
    geometry = (
        {"x": 0.8, "y": 400, "text": "Label"}
        if element_type == "text"
        else {"x0": 0.8, "y0": 400, "x1": 1.4, "y1": 80, "text": "Label"}
    )
    element = {
        "id": "saved",
        "type": element_type,
        "axes_target": "primary",
        "coord_space": "data",
        "geometry": geometry,
        "style": {},
    }
    harness = SimpleNamespace(
        _combined_plot_preview_fig=old,
        _resolve_plot_element_axes=lambda fig: {"primary": fig.axes[0]},
    )
    migrate = app.UnifiedApp._migrate_combined_text_coordinates
    assert migrate(harness, new, [element])
    assert element["coord_space"] == "data_x_axes_y"
    assert geometry.get("y", geometry.get("y0")) == 0.25
    if element_type != "text":
        assert geometry["y1"] == 0.05
        assert (geometry["x0"], geometry["x1"]) == (0.8, 1.4)
    saved = deepcopy(element)
    assert not migrate(harness, new, [element])
    assert element == saved
    renderer = app.AnnotationRenderer()
    artist = renderer._render_element(after, element)
    new.canvas.draw()
    transform = (
        artist.get_transform() if element_type == "text" else artist.get_anncoords()
    )
    point = (0.8, 0.25)
    assert after.transAxes.inverted().transform(transform.transform(point))[1] == (
        pytest.approx(0.25)
    )
    after.set_ylim(-100, 2000)
    assert renderer.update_artists(after, element, [artist])
    new.canvas.draw()
    assert after.transAxes.inverted().transform(transform.transform(point))[1] == (
        pytest.approx(0.25)
    )


def test_placeholder_does_not_finalize_or_advance_progress(app):
    """Pass an empty async figure to the real finalizer; expect no UI work.

    Takes the isolated app and returns None. Missing harness collaborators make
    any attempted placeholder setup fail rather than hiding premature progress.
    """
    fig = app.Figure()
    fig._gl260_combined_real_figure = False
    app.UnifiedApp._finalize_combined_plot_display(
        SimpleNamespace(), SimpleNamespace(), SimpleNamespace(figure=fig)
    )


def test_new_combined_request_resets_progress_before_submission(app):
    """Run request orchestration without executing its detached worker.

    Takes the isolated app; returns None. Records stage updates and submission
    order in local state. Assertions expose carried-over finalization percentages.
    """
    events = []
    harness = SimpleNamespace(
        _set_combined_render_busy=lambda busy: None,
        _update_plot_loading_overlay_progress=lambda frame, **kw: events.append(kw),
        _combined_plot_config=lambda args, mode: {},
        _current_solubility_workflow=lambda: "Analysis",
        _combined_render_runner=SimpleNamespace(
            submit=lambda *args: events.append("submitted") or 42
        ),
    )
    app.UnifiedApp._start_combined_render_async(
        harness,
        {},
        warn_on_failure=False,
        frame=SimpleNamespace(_plot_loading_progress_value=92.0),
        canvas=object(),
    )
    assert events[0]["progress"] == 0.0
    assert events[0]["reset"] is True
    assert events[1] == "submitted"
    assert events[2]["progress"] == 20.0


def test_install_profile_defers_partial_draws_but_keeps_final_verification(
    app, monkeypatch
):
    """Measure profile rasterization and exercise the final layout authority.

    Uses isolated app/monkeypatch fixtures; returns None. Times identical real
    Agg data with normal and deferred profile solves, counts draws, and verifies
    the final figure. Mutates only a transient figure; failed assertions propagate.
    """
    fig = app.Figure(figsize=(10, 6))
    canvas = app.FigureCanvasAgg(fig)
    axis = fig.add_subplot()
    axis._gl260_axis_role = "primary"
    axis.plot(app.np.linspace(0, 1, 50000), app.np.linspace(0, 1, 50000))
    axis.set_xlabel("Elapsed Time (days)")
    axis.set_ylabel("Pressure (PSIg)")
    manager = app.PlotLayoutManager(fig)
    manager.register_axes(axis)
    fig._gl260_layout_manager = manager
    draws = []
    original = canvas.draw

    def draw():
        """Count a real Agg draw; return its result and propagate render errors."""
        draws.append(1)
        return original()

    monkeypatch.setattr(canvas, "draw", draw)
    started = time.perf_counter()
    app._apply_layout_profile_to_figure(fig, "fig_combined_triple_axis", "display")
    baseline = time.perf_counter() - started
    baseline_draws = len(draws)
    assert baseline_draws > 0
    draws.clear()
    started = time.perf_counter()
    app._apply_layout_profile_to_figure(
        fig, "fig_combined_triple_axis", "display", defer_combined_draw=True
    )
    deferred = time.perf_counter() - started
    assert not draws
    result = app._verify_combined_final_canvas_layout(fig, force=True)
    assert draws
    assert not any("failed" in issue for issue in result.get("issues", []))
    print(
        f"Profile apply: {baseline:.4f}s/{baseline_draws} draws -> "
        f"{deferred:.4f}s/0 draws; final verification retained"
    )


def test_mixed_arrow_endpoints_reach_plot_edge(app):
    """Check placement and drag conversion near the lower plot boundary.

    Takes the app fixture; returns None. Uses real axes and a minimal controller
    state. Arrow/callout endpoints retain fractional y=0.01 while text retains
    its 0.04 inset; no settings or visible UI are changed.
    """
    fig = app.Figure()
    app.FigureCanvasAgg(fig)
    axis = fig.add_subplot()
    axis.set_xlim(0, 2)
    axis.set_ylim(0, 1250)
    x, y = axis.transAxes.transform((0.5, 0.01))
    event = SimpleNamespace(x=x, y=y)
    harness = SimpleNamespace(_placing_type=None, selected_element=lambda: None)
    harness._event_coords = app.PlotAnnotationsController._event_coords.__get__(harness)
    for element_type in ("arrow", "callout", "text"):
        harness._placing_type = element_type
        result = app.PlotAnnotationsController._event_coords_for_axis(
            harness, event, "data_x_axes_y", axis
        )
        assert result == pytest.approx((1.0, 0.04 if element_type == "text" else 0.01))
        harness._placing_type = None
        harness.selected_element = lambda: {"type": element_type}
        assert harness._event_coords(event, "data_x_axes_y", axis) == pytest.approx(
            result
        )


def test_worker_geometry_does_not_acknowledge_final_verification(app, monkeypatch):
    """Build a packet through the real worker boundary using a transient figure.

    Takes app/monkeypatch fixtures and returns None. Replaces only artist assembly
    and signature measurement. The resulting packet must retain provisional
    geometry without declaring that the final installed canvas has been verified.
    """
    fig = app.Figure()
    axis = fig.add_subplot()
    monkeypatch.setattr(app, "_layout_health_axis_for_role", lambda fig, role: axis)
    monkeypatch.setattr(
        app, "_combined_final_layout_geometry_signature", lambda fig, ax: ("worker",)
    )
    harness = SimpleNamespace(_build_combined_triple_axis_from_state=lambda **kw: fig)
    packet = SimpleNamespace(args=(), fig_size=(10, 6), render_ctx=None, perf={})
    app.UnifiedApp._build_combined_packet_figure(
        harness, packet, mode="display", config={}, workflow_key="Analysis"
    )
    assert packet.figure is fig
    assert fig._gl260_combined_worker_geometry_signature == ("worker",)
    assert not hasattr(fig, "_gl260_combined_final_layout_signature")
