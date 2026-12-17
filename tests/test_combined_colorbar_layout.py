"""Rendered combined colorbar lifecycle regression checks."""

from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


def test_colorbar_initializes_renderer_for_worker_figure(app):
    """Create a temperature scale before a worker Figure has a raster backend.

    Takes the isolated app fixture and returns None. Creates and closes a local
    figure; verifies the real worker construction contract without installing a
    renderer in the test. Assertion failures expose missing colorbar creation.
    """
    fig = app.Figure(figsize=(11, 8.5))
    axis = fig.add_subplot()
    visual = app.TemperatureVisual(
        [0, 1],
        [20, 30],
        dict(
            colormap="turbo",
            show_colorbar=True,
            colorbar_location="right",
            colorbar_width=0.025,
            colorbar_pad=0.02,
            label="Temperature (C)",
        ),
        "z",
    )
    try:
        assert not callable(getattr(fig.canvas, "get_renderer", None))
        assert app.create_temperature_colorbar(fig, axis, visual) is not None
        assert fig._gl260_temperature_colorbar_status["created"]
        fig.canvas.draw()
        assert any(getattr(a, "_gl260_temperature_colorbar", False) for a in fig.axes)
    finally:
        app.plt.close(fig)


@pytest.mark.parametrize("size", [(17, 8.5), (11, 8.5)])
def test_colorbar_reflow_ignores_title_and_legend(app, size):
    """Keep the bar on canvas across reflows with exterior text.

    Inputs are the isolated app and figure inches; returns None. Creates and
    closes an Agg figure only; assertion failures expose geometry regressions.
    """
    fig = app.Figure(figsize=size)
    app.FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax._gl260_axis_role = "primary"
    ax.set_ylabel("Pressure (PSIg)")
    right = ax.twinx()
    right._gl260_axis_role = "right"
    right.set_ylabel("First Derivative Moving Average (PSIg/hour)")
    ax.set_title("Sodium carbonate | PR-31626 | Batch 5", x=1.4)
    fig._gl260_title_text = ax.title
    ax.legend([app.Line2D([], [])], ["Pressure"], bbox_to_anchor=(1.7, 0.5))
    config = dict(
        colormap="turbo",
        show_colorbar=True,
        colorbar_location="right",
        colorbar_width=0.025,
        colorbar_pad=0.02,
        label="Temperature (C)",
    )
    visual = app.TemperatureVisual([0, 1], [20, 30], config, "z")
    try:
        app.create_temperature_colorbar(fig, ax, visual, detached_axis_pad_pts=6)
        for _ in range(3):
            app.reflow_temperature_colorbar(fig)
            fig.canvas.draw()
            bar = fig._gl260_layout_artists["temperature_colorbar_axes"]
            bounds = bar.get_tightbbox(fig.canvas.get_renderer()).transformed(
                fig.transFigure.inverted()
            )
            assert bounds.x1 <= 1.005, (bounds, ax.get_position())
        assert ax.get_position().width > 0.55
        app._center_combined_title_to_visual_envelope(fig)
        centered_x = ax.title.get_position()[0]
        for _ in range(3):
            app._center_combined_title_to_visual_envelope(fig)
            assert ax.title.get_position()[0] == pytest.approx(centered_x)
    finally:
        app.plt.close(fig)


@pytest.mark.parametrize("mode,size", [("display", (17, 8.5)), ("export", (11, 8.5))])
def test_combined_background_final_geometry(app, monkeypatch, mode, size):
    """Verify real builder, wizard and repeated finalization preserve geometry.

    Inputs specify the isolated app and display/export target. Returns None;
    mutates only monkeypatched settings and a transient figure. Errors propagate.
    """
    monkeypatch.setitem(app.settings, "temperature_visualization", "background")
    x = app.np.linspace(0, 1, 100)
    ctx = app.RenderContext(
        data_ctx={
            "series_np": {
                "x": x,
                "y1": 800 * (1 - x),
                "y2": -200 * x,
                "z": 20 + 10 * x,
            },
            "selected_columns": {
                "x": "Elapsed",
                "y1": "Pressure",
                "y2": "Derivative",
                "z": "Temperature",
            },
        },
        cycle_ctx={},
        overlay_ctx={},
        gates_ctx={"show_main_legend": True},
        style_ctx={},
        layout_ctx={},
        plot_elements_ctx={},
    )
    fig = app.build_combined_triple_axis_figure(
        0,
        1,
        0,
        800,
        20,
        30,
        -200,
        1000,
        True,
        True,
        True,
        True,
        "",
        "Sodium carbonate | PR-31626 | Batch 5",
        1,
        0.5,
        100,
        50,
        5,
        1,
        200,
        100,
        True,
        True,
        1.08,
        right_dataset_key="y2",
        third_dataset_key="none",
        render_ctx=ctx,
        mode=mode,
        fig_size=size,
        baseline_margins={
            "left": 0.0444,
            "right": 0.9712,
            "top": 0.88,
            "bottom": 0.138,
        },
    )
    try:
        axis = app._layout_health_axis_for_role(fig, "primary")
        for _ in range(2):
            app.layout_health_autofix(
                fig,
                "fig_combined_triple_axis",
                mode,
                {"layout_health_autofix_enabled": True},
            )
            app._verify_combined_final_canvas_layout(fig, force=True)
            fig.canvas.draw()
            bar = fig._gl260_layout_artists["temperature_colorbar_axes"]
            bounds = bar.get_tightbbox(fig.canvas.get_renderer()).transformed(
                fig.transFigure.inverted()
            )
            assert bounds.x1 <= 1.005, bounds
            assert bounds.x0 > axis.get_position().x1
            assert axis.get_position().width > 0.65, axis.get_position()
        assert (
            len(
                [
                    a
                    for a in fig.axes
                    if getattr(a, "_gl260_temperature_colorbar", False)
                ]
            )
            == 1
        )
    finally:
        app.plt.close(fig)


@pytest.mark.parametrize(
    "name",
    [
        "_regression_test_combined_layout_suggestion_collection_prefers_current_target",
        "_regression_test_combined_final_layout_health_resolves_artist_collisions",
    ],
)
def test_existing_layout_contracts(app, name):
    """Run focused existing layout/wizard contracts; errors propagate, no return.

    The isolated application supplies fixture-owning checks that restore state.
    """
    getattr(app, name)()


def test_wizard_apply_preserves_reserved_margin(app, monkeypatch):
    """Apply measured margins through current controls and require a full rebuild.

    Inputs are the isolated app and monkeypatch. Returns None; replaces settings
    and save/UI callbacks for this test only. Assertion errors propagate.
    """
    monkeypatch.setattr(app, "settings", dict(app.settings))
    monkeypatch.setitem(
        app.settings, "layout_profiles", app._normalize_layout_profiles({})
    )
    monkeypatch.setattr(app, "_save_settings_to_disk", lambda: None)
    refreshed = []
    variable = SimpleNamespace(set=lambda value: None)
    harness = SimpleNamespace(
        combined_temp_labelpad=variable,
        combined_deriv_labelpad=variable,
        combined_deriv_axis_offset=variable,
        _mark_plot_layout_dirty=lambda *args: None,
        _refresh_plot_for_plot_id=lambda *args, **kwargs: refreshed.append(kwargs),
    )
    suggestions = {
        "display": {"margins": {"right": 0.84}, "axis_labelpads": {"derivative": 24}},
        "export": {"margins": {"right": 0.82}},
    }
    assert app.UnifiedApp._apply_combined_layout_suggestions_to_settings(
        harness, suggestions, refresh_open_preview=False
    )
    profile = app._get_layout_profile("fig_combined_triple_axis")
    assert profile["display"]["margins"]["right"] == pytest.approx(0.84)
    assert profile["export"]["margins"]["right"] == pytest.approx(0.82)
    assert refreshed and refreshed[-1]["force_full_rebuild"]
