"""Exercise proportional cycle-legend corner gestures and saved render sizing."""

from types import SimpleNamespace

import pytest
from matplotlib.backend_bases import MouseEvent, PickEvent
from matplotlib.patches import Patch

pytest_plugins = ("test_reaction_endpoint_calibration",)


def _legend(app, monkeypatch):
    """Return an isolated Agg figure, cycle Legend and intercepted settings saves.

    Inputs are the imported application and pytest monkeypatch fixture. Creates
    local artists, replaces settings/save hooks, and returns (figure, legend,
    saves). Construction errors propagate; no user settings are written.
    """
    monkeypatch.setattr(app, "settings", {})
    saves = []
    monkeypatch.setattr(app, "_save_settings_to_disk", lambda: saves.append(True))
    fig = app.Figure(figsize=(9, 6), dpi=120)
    app.FigureCanvasAgg(fig)
    axis = fig.subplots()
    handles = [
        app.Line2D([], [], marker="o", label="Peak"),
        Patch(color="none", label="Cycles: 12"),
    ]
    legend = axis.legend(handles=handles, title="Pressure", fontsize=14)
    legend._combined_cycle_legend = True
    legend._gl260_cycle_trace_key = "pressure"
    app._make_legend_draggable(legend)
    fig.canvas.draw()
    return fig, legend, saves


@pytest.mark.parametrize(
    "left,bottom", [(False, False), (True, False), (False, True), (True, True)]
)
def test_corner_scale_and_refresh(app, monkeypatch, left, bottom):
    """Resize from each corner, preserving the opposite corner and saved size.

    Inputs select the corner on an isolated real Matplotlib legend. Returns
    None; dispatches production canvas callbacks, renders Agg/SVG and checks
    shrink/grow geometry, no click-only save, and repeated styling consistency.
    Assertions or rendering errors propagate; disk saves are intercepted.
    """
    import io

    fig, legend, saves = _legend(app, monkeypatch)
    canvas = fig.canvas
    start = legend.get_window_extent(canvas.get_renderer()).frozen()
    x = start.x0 + 1 if left else start.x1 - 1
    y = start.y0 + 1 if bottom else start.y1 - 1
    anchor = (start.x1 if left else start.x0, start.y1 if bottom else start.y0)
    press = MouseEvent("button_press_event", canvas, x, y, button=1)
    canvas.callbacks.process("button_press_event", press)
    controller = legend._draggable
    assert controller._resize is not None
    release = MouseEvent("button_release_event", canvas, x, y, button=1)
    canvas.callbacks.process("button_release_event", release)
    assert saves == []
    for factor in (0.55, 1.4):
        canvas.callbacks.process("button_press_event", press)
        motion = MouseEvent(
            "motion_notify_event",
            canvas,
            anchor[0] + (x - anchor[0]) * factor,
            anchor[1] + (y - anchor[1]) * factor,
            button=1,
        )
        canvas.callbacks.process("motion_notify_event", motion)
        canvas.draw()
        resized = legend.get_window_extent(canvas.get_renderer()).frozen()
        assert resized.width / resized.height == pytest.approx(
            start.width / start.height, rel=1e-9
        )
        assert (resized.x1 if left else resized.x0) == pytest.approx(anchor[0])
        assert (resized.y1 if bottom else resized.y0) == pytest.approx(anchor[1])
        canvas.callbacks.process("button_release_event", motion)
        scale = legend._gl260_uniform_scale
        key = app._combined_cycle_legend_identity(legend)
        assert app.settings["combined_cycle_legend_scales"][key] == scale
        # Restore the original geometry for the independent enlargement gesture.
        if factor < 1:
            app._scale_combined_cycle_legend(legend, 1)
            legend.set_loc("upper right")
            canvas.draw()
    assert len(saves) == 2
    app._enforce_gl260_legend_sizing(fig, 14, 14)
    canvas.draw()
    styled = legend.get_window_extent(canvas.get_renderer()).frozen()
    app._enforce_gl260_legend_sizing(fig, 14, 14)
    canvas.draw()
    repeated = legend.get_window_extent(canvas.get_renderer())
    assert repeated.bounds == pytest.approx(styled.bounds)
    output = io.BytesIO()
    fig.savefig(output, format="svg")
    assert b"<svg" in output.getvalue()


def test_move_lock_and_invalid_saved_scale(app, monkeypatch):
    """Preserve native movement, lock policy and malformed-settings fallback.

    Uses isolated app settings and Agg artists; returns None. Sends real pick,
    motion and release events, mutates only local artists/settings, and raises
    assertions on movement regressions or invalid saved-scale handling.
    """
    fig, legend, saves = _legend(app, monkeypatch)
    canvas = fig.canvas
    bbox = legend.get_window_extent(canvas.get_renderer()).frozen()
    mouse = MouseEvent(
        "button_press_event",
        canvas,
        (bbox.x0 + bbox.x1) / 2,
        (bbox.y0 + bbox.y1) / 2,
        button=1,
    )
    pick = PickEvent("pick_event", canvas, mouse, legend)
    controller = legend._draggable
    controller.on_pick(pick)
    assert controller.got_artist and controller._resize is None
    controller.on_motion(SimpleNamespace(x=mouse.x + 20, y=mouse.y + 15))
    controller.on_release(mouse)
    canvas.draw()
    moved = legend.get_window_extent(canvas.get_renderer())
    assert moved.x0 == pytest.approx(bbox.x0 + 20)
    assert moved.y0 == pytest.approx(bbox.y0 + 15)
    assert saves == []
    app.settings["combined_cycle_legend_lock_position"] = True
    controller.on_pick(pick)
    assert not controller.got_artist
    key = app._combined_cycle_legend_identity(legend)
    for invalid in (None, "bad", float("nan"), float("inf")):
        app.settings["combined_cycle_legend_scales"] = {key: invalid}
        assert app._saved_combined_cycle_legend_scale(legend) == 1
    app._make_legend_draggable(legend, enabled=False)
    assert legend._draggable is None


def test_tk_resize_and_rebuilt_legend(app, monkeypatch):
    """Paint a corner resize on TkAgg and restore its size on a rebuilt legend.

    Inputs are isolated app/monkeypatch fixtures. Returns None; opens and closes
    a private Tk root, dispatches real canvas events and restyles a fresh artist.
    Saves are intercepted; assertion/Tk errors propagate and teardown always runs.
    """
    fig, legend, _saves = _legend(app, monkeypatch)
    root = app.tk.Tk()
    try:
        root.geometry("900x600+0+0")
        canvas = app.FigureCanvasTkAgg(fig, master=root)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        root.update()
        canvas.draw()
        bbox = legend.get_window_extent(canvas.get_renderer()).frozen()
        press = MouseEvent(
            "button_press_event", canvas, bbox.x1 - 1, bbox.y1 - 1, button=1
        )
        canvas.callbacks.process("button_press_event", press)
        motion = MouseEvent(
            "motion_notify_event",
            canvas,
            bbox.x0 + bbox.width * 0.7,
            bbox.y0 + bbox.height * 0.7,
            button=1,
        )
        canvas.callbacks.process("motion_notify_event", motion)
        canvas.callbacks.process("button_release_event", motion)
        root.update()
        assert not fig.stale
        assert 0.6 < legend._gl260_uniform_scale < 0.8
        resized = legend.get_window_extent(canvas.get_renderer())
        assert resized.x0 == pytest.approx(bbox.x0)
        assert resized.y0 == pytest.approx(bbox.y0)
        rebuilt = legend.axes.legend(handles=[app.Line2D([], [], label="Cycles: 12")])
        rebuilt._combined_cycle_legend = True
        rebuilt._gl260_cycle_trace_key = "pressure"
        app._enforce_gl260_legend_sizing(fig, 14, 14)
        assert rebuilt._gl260_uniform_scale == legend._gl260_uniform_scale
    finally:
        root.destroy()
        app.plt.close(fig)
